"""Static checks for the H2 production deployment configuration.

These tests are intentionally independent from a running Docker daemon so they
can run locally during review. Runtime checks (HTTPS, registration disabled,
backup/restore, resource limits) are executed on the deployment host.
"""

import re
import shutil
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PROD_COMPOSE = ROOT / "deploy" / "docker-compose.prod.yml"
BASE_COMPOSE = ROOT / "docker-compose.yml"

APP_SERVER_SERVICES = [
    "cvat_server",
    "cvat_worker_utils",
    "cvat_worker_import",
    "cvat_worker_export",
    "cvat_worker_annotation",
    "cvat_worker_webhooks",
    "cvat_worker_quality_reports",
    "cvat_worker_chunks",
    "cvat_worker_consensus",
]
APP_SERVICES = APP_SERVER_SERVICES + ["cvat_ui"]
INFRA_SERVICES = [
    "cvat_db",
    "cvat_redis_inmem",
    "cvat_redis_ondisk",
    "traefik",
    "cvat_opa",
    "cvat_clickhouse",
    "cvat_vector",
    "cvat_grafana",
]
ALL_SERVICES = APP_SERVICES + INFRA_SERVICES

REQUIRED_SECRET_ENV = [
    "DJANGO_SECRET_KEY",
    "CVAT_POSTGRES_PASSWORD",
    "CVAT_REDIS_INMEM_PASSWORD",
    "CVAT_REDIS_ONDISK_PASSWORD",
    "CLICKHOUSE_PASSWORD",
    "GRAFANA_ADMIN_PASSWORD",
    "CVAT_HOST",
    "ALLOWED_HOSTS",
    "CSRF_TRUSTED_ORIGINS",
    "CVAT_BASE_URL",
]

DIGEST_RE = re.compile(r"@sha256:[0-9a-f]{64}$")
PINNED_IMAGE_RE = re.compile(r"^[^@]+@sha256:[0-9a-f]{64}$")


class _ComposeLoader(yaml.SafeLoader):
    pass


def _construct_override(loader, node):
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    return loader.construct_mapping(node, deep=True)


def _construct_reset(loader, node):
    return None


_ComposeLoader.add_constructor("!override", _construct_override)
_ComposeLoader.add_constructor("!reset", _construct_reset)


def load_yaml(path: Path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_ComposeLoader)


class H2ConfigTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_yaml(BASE_COMPOSE)
        cls.prod = load_yaml(PROD_COMPOSE)
        cls.prod_text = PROD_COMPOSE.read_text(encoding="utf-8")
        cls.services = cls.prod["services"]

    def test_all_base_services_are_overridden_and_h3_adds_only_tool3d(self):
        self.assertEqual(set(self.base["services"]), set(ALL_SERVICES))
        self.assertEqual(set(self.services), set(ALL_SERVICES) | {"tool3d"})

    def test_app_images_built_from_source_and_company_named(self):
        for name in APP_SERVER_SERVICES:
            svc = self.services[name]
            self.assertEqual(svc["image"], "brycen/cvat-server:2.87.0", name)
        self.assertEqual(self.services["cvat_ui"]["image"], "brycen/cvat-ui:2.87.0")
        self.assertIn("build", self.services["cvat_server"])
        self.assertIn("build", self.services["cvat_ui"])
        for name, svc in self.services.items():
            image = svc.get("image", "")
            self.assertFalse(image.startswith("cvat/"), f"{name} uses stock image {image}")

    def test_dependency_images_are_pinned_by_digest(self):
        for name in INFRA_SERVICES:
            image = self.services[name].get("image", "")
            self.assertRegex(image, PINNED_IMAGE_RE, f"{name} image is not digest-pinned")
            self.assertNotIn(":latest", image, f"{name} uses latest")
        build_args_server = self.services["cvat_server"]["build"].get("args", {})
        build_args_ui = self.services["cvat_ui"]["build"].get("args", {})
        self.assertRegex(build_args_server.get("BASE_IMAGE", ""), PINNED_IMAGE_RE)
        self.assertRegex(build_args_ui.get("NODE_IMAGE", ""), PINNED_IMAGE_RE)
        self.assertRegex(build_args_ui.get("NGINX_IMAGE", ""), PINNED_IMAGE_RE)
        # Defaults in the Dockerfiles must be pinned too, not mutable tags.
        dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        dockerfile_ui = (ROOT / "Dockerfile.ui").read_text(encoding="utf-8")
        base_arg = re.search(r"^ARG BASE_IMAGE=(\S+)", dockerfile, re.M)
        node_arg = re.search(r"^ARG NODE_IMAGE=(\S+)", dockerfile_ui, re.M)
        nginx_arg = re.search(r"^ARG NGINX_IMAGE=(\S+)", dockerfile_ui, re.M)
        self.assertIsNotNone(base_arg)
        self.assertIsNotNone(node_arg)
        self.assertIsNotNone(nginx_arg)
        for match in (base_arg, node_arg, nginx_arg):
            self.assertRegex(match.group(1), PINNED_IMAGE_RE)

    def test_secrets_are_mandatory_and_defaults_removed(self):
        for var in REQUIRED_SECRET_ENV:
            self.assertIn(f"${{{var}:?", self.prod_text, f"{var} must be mandatory")
            self.assertNotIn(f"${{{var}:-", self.prod_text, f"{var} has a default")
        db_env = self.services["cvat_db"]["environment"]
        self.assertEqual(db_env.get("POSTGRES_HOST_AUTH_METHOD"), "scram-sha-256")
        self.assertNotIn("trust", str(db_env))
        self.assertIn("POSTGRES_PASSWORD", db_env)
        self.assertNotIn("POSTGRES_PASSWORD: ''", self.prod_text)
        clickhouse = self.services["cvat_clickhouse"]["environment"]
        self.assertIn("${CLICKHOUSE_PASSWORD:?", clickhouse.get("CLICKHOUSE_PASSWORD", ""))
        self.assertNotEqual(clickhouse.get("CLICKHOUSE_PASSWORD"), "user")
        for name in ("cvat_vector", "cvat_grafana"):
            self.assertIn(
                "${CLICKHOUSE_PASSWORD:?", self.services[name]["environment"]["CLICKHOUSE_PASSWORD"]
            )
        self.assertNotIn("CLICKHOUSE_PASSWORD: user", self.prod_text)
        self.assertIn(
            "${GRAFANA_ADMIN_PASSWORD:?",
            self.services["cvat_grafana"]["environment"]["GF_SECURITY_ADMIN_PASSWORD"],
        )
        for name in APP_SERVER_SERVICES:
            env = self.services[name]["environment"]
            for var in (
                "DJANGO_SECRET_KEY",
                "ALLOWED_HOSTS",
                "CSRF_TRUSTED_ORIGINS",
                "CVAT_BASE_URL",
                "CVAT_HOST",
                "CVAT_POSTGRES_PASSWORD",
                "CVAT_REDIS_INMEM_PASSWORD",
                "CVAT_REDIS_ONDISK_PASSWORD",
            ):
                self.assertIn(var, env, f"{name} missing {var}")
                self.assertIn(f"${{{var}:?", env[var], f"{name} {var} not mandatory")
        for name in APP_SERVER_SERVICES:
            self.assertIn("CLICKHOUSE_PASSWORD", self.services[name]["environment"], name)

    def test_redis_kvrocks_require_password(self):
        redis_cmd = " ".join(self.services["cvat_redis_inmem"].get("command", []))
        self.assertIn("requirepass", redis_cmd)
        self.assertIn("CVAT_REDIS_INMEM_PASSWORD", redis_cmd)
        redis_health = " ".join(self.services["cvat_redis_inmem"]["healthcheck"]["test"])
        self.assertIn("CVAT_REDIS_INMEM_PASSWORD", redis_health)
        kvrocks_cmd = " ".join(self.services["cvat_redis_ondisk"].get("command", []))
        self.assertIn("requirepass", kvrocks_cmd)
        self.assertIn("CVAT_REDIS_ONDISK_PASSWORD", kvrocks_cmd)
        self.assertIn("CVAT_REDIS_ONDISK_PASSWORD", self.services["cvat_redis_ondisk"]["environment"])

    def test_restart_logging_and_resource_limits_every_service(self):
        for name in ALL_SERVICES:
            svc = self.services[name]
            self.assertEqual(svc.get("restart"), "unless-stopped", name)
            options = svc.get("logging", {}).get("options", {})
            self.assertIn("max-size", options, name)
            self.assertIn("max-file", options, name)
            limits = svc.get("deploy", {}).get("resources", {}).get("limits", {})
            self.assertIn("cpus", limits, name)
            self.assertIn("memory", limits, name)

    def test_only_traefik_publishes_ports(self):
        self.assertEqual(self.services["traefik"]["ports"], ["80:80", "443:443"])
        for name in ALL_SERVICES:
            if name == "traefik":
                continue
            self.assertNotIn("ports", self.services[name], f"{name} must not publish ports")

    def test_https_in_traefik_with_internal_cert(self):
        env = self.services["traefik"]["environment"]
        self.assertEqual(env["TRAEFIK_ENTRYPOINTS_web_ADDRESS"], ":80")
        self.assertEqual(env["TRAEFIK_ENTRYPOINTS_websecure_ADDRESS"], ":443")
        self.assertEqual(env["TRAEFIK_ENTRYPOINTS_web_HTTP_REDIRECTIONS_ENTRYPOINT_TO"], "websecure")
        self.assertEqual(env["TRAEFIK_ENTRYPOINTS_web_HTTP_REDIRECTIONS_ENTRYPOINT_SCHEME"], "https")
        self.assertNotIn("ACME", self.prod_text.upper())
        self.assertNotIn("lets-encrypt", self.prod_text)
        for name in ("cvat_server", "cvat_ui"):
            labels = self.services[name]["labels"]
            router = "cvat" if name == "cvat_server" else "cvat-ui"
            self.assertEqual(labels[f"traefik.http.routers.{router}.entrypoints"], "websecure")
            self.assertEqual(labels[f"traefik.http.routers.{router}.tls"], "true")
            self.assertNotIn("\n", labels[f"traefik.http.routers.{router}.rule"], router)
        rules_dir = ROOT / "deploy" / "traefik" / "rules"
        self.assertTrue((rules_dir / "tls.yml").is_file())
        tls_cfg = load_yaml(rules_dir / "tls.yml")
        certs = tls_cfg["tls"]["certificates"]
        self.assertTrue(any(c.get("certFile") and c.get("keyFile") for c in certs))
        store = tls_cfg["tls"]["stores"]["default"]["defaultCertificate"]
        self.assertTrue(store.get("certFile") and store.get("keyFile"))
        grafana_rules = load_yaml(rules_dir / "grafana.yml")
        for router in grafana_rules["http"]["routers"].values():
            self.assertEqual(router.get("entryPoints"), ["websecure"])
            self.assertIn("tls", router)
        for name in ("cvat_db", "cvat_redis_inmem", "cvat_redis_ondisk",
                     "cvat_clickhouse", "cvat_opa"):
            self.assertNotIn("ports", self.services[name], name)

    def test_backup_restore_and_secret_scripts(self):
        deploy = ROOT / "deploy"
        for filename in (
            "backup.sh",
            "restore.sh",
            "init-secrets.sh",
            "compose.sh",
            "README.md",
            ".env.example",
        ):
            self.assertTrue((deploy / filename).is_file(), filename)
        backup = (deploy / "backup.sh").read_text(encoding="utf-8")
        restore = (deploy / "restore.sh").read_text(encoding="utf-8")
        init_secrets = (deploy / "init-secrets.sh").read_text(encoding="utf-8")
        env_example = (deploy / ".env.example").read_text(encoding="utf-8")
        for text, label in ((backup, "backup"), (restore, "restore")):
            self.assertIn("set -euo pipefail", text, label)
            self.assertIn("compose.sh", text, label)
        self.assertIn("pg_dump", backup)
        self.assertIn("cvat_data", backup)
        self.assertIn("cvat_keys", backup)
        self.assertIn("sha256sum", backup)
        self.assertIn("pg_restore", restore)
        self.assertIn("cvat_data", restore)
        self.assertIn("cvat_keys", restore)
        self.assertIn("--yes", restore)
        self.assertIn("tar -xzpf -", restore)
        self.assertIn("docker run --rm -i", restore)
        self.assertIn("chmod 600", init_secrets)
        self.assertIn("openssl rand", init_secrets)
        self.assertIn("cvat-server", init_secrets)
        for var in REQUIRED_SECRET_ENV:
            self.assertIn(var, env_example)
            if var not in ("CVAT_HOST", "ALLOWED_HOSTS", "CSRF_TRUSTED_ORIGINS", "CVAT_BASE_URL"):
                self.assertIn(var, init_secrets)
        # No real secret value in the committed example or scripts.
        self.assertNotRegex(env_example, r"=[0-9a-fA-F]{32,}")
        self.assertRegex(self.prod_text, r"(?m)^\s*POSTGRES_PASSWORD: \$\{CVAT_POSTGRES_PASSWORD:\?")
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in ("/deploy/.env", "/deploy/certs/", "/deploy/backups/"):
            self.assertIn(pattern, gitignore)
        bash = shutil.which("bash")
        if bash:
            for script in ("backup.sh", "restore.sh", "init-secrets.sh", "compose.sh"):
                result = subprocess.run(
                    [bash, "-n", f"deploy/{script}"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, f"{script}: {result.stderr}")

    def test_production_settings_and_registration_disabled(self):
        production = (ROOT / "cvat" / "settings" / "production.py").read_text(encoding="utf-8")
        for expected in (
            "ALLOW_REGISTRATION = False",
            "SESSION_COOKIE_SECURE = True",
            "CSRF_COOKIE_SECURE = True",
            "SECURE_SSL_REDIRECT = True",
            "SECURE_HSTS_SECONDS",
            "CSRF_TRUSTED_ORIGINS",
            'ALLOWED_HOSTS',
        ):
            self.assertIn(expected, production)
        self.assertIn("ImproperlyConfigured", production)
        self.assertIn('"*"', production)
        self.assertIn("InternalServiceTLSMiddleware", production)
        iam_urls = (ROOT / "cvat" / "apps" / "iam" / "urls.py").read_text(encoding="utf-8")
        self.assertIn("ALLOW_REGISTRATION", iam_urls)
        self.assertRegex(
            iam_urls,
            r"if getattr\(settings,\s*\"ALLOW_REGISTRATION\",\s*True\):",
        )


if __name__ == "__main__":
    unittest.main()
