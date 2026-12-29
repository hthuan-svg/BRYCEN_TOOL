# Progress

- Đã lập baseline tài liệu Tool 3D theo code ở `tool3d-v2` / commit `426a00b83`: Features, Routes, UI, Dependencies và Security Notes.
- F-ID được reset theo baseline hiện tại vì tài liệu cũ không có trong repo/lịch sử.
- Đã chạy hai lượt suite Tool3D: Python 81/81 và Node 55/55 đạt ở cả hai lượt; 0 hỏng. Python test dùng workspace/temp giả riêng; không sửa mã Tool3D/test.
- Rà soát độc lập đã làm rõ giới hạn body: 2 MiB áp dụng cho route server chính, Status Manager có giới hạn riêng.
- Đã thêm `docs/BASELINE.md`, `docs/NOTES.md`, `docs/MANUAL_TESTS.md`; checklist F1–F30 chưa chạy thủ công.
