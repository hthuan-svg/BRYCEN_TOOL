# Notes

## Tool3D test baseline — 2026-12-29

### Lượt đầu

| Lượt | Suite | Đạt | Hỏng | Lỗi runner/test | Bỏ qua | Exit |
|---|---|---:|---:|---:|---:|---:|
| Đầu | Python `unittest` (12 file) | 81 | 0 | 0 | 0 | 0 |
| Đầu | Node `node:test` (9 file) | 55 | 0 | 0 | 0 | 0 |
| Đầu | **Tổng** | **136** | **0** | **0** | **0** | — |
| Cuối | Python `unittest` (12 file) | 81 | 0 | 0 | 0 | 0 |
| Cuối | Node `node:test` (9 file) | 55 | 0 | 0 | 0 | 0 |
| Cuối | **Tổng** | **136** | **0** | **0** | **0** | — |

### Nhóm nguyên nhân test hỏng

Không có test hỏng ở hai lượt, nên không có nguyên nhân hỏng để phân loại. Các nhóm assertion/behavior, setup/dependency, timing/concurrency và runner/environment đều có 0 failure. Không sửa test hoặc mã công cụ.

Một warning được in trong output của cả hai lượt không phải test failure: `test_post_commit_audit_error_is_returned_as_warning` (`services/tool3d/tests/test_scene_refresh.py:53-62`) cố ý inject `PermissionError('work-info file is locked')`, rồi xác nhận lỗi audit được trả dưới dạng warning. Suite Python kết thúc `OK` ở cả hai lượt với exit code 0.

### Lượt chạy lại

Đã chạy lại cùng hai lệnh, cùng scope sau khi cập nhật tài liệu. Kết quả giữ nguyên: 136 đạt, 0 hỏng/lỗi/bỏ qua; exit code của Python và Node đều 0. Không có lỗi cần sửa.
