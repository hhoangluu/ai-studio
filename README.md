# AI Game Studio

Studio làm game chạy bằng các agent Claude Code. Agent làm việc tự động trong phạm vi bạn đã duyệt, và luôn dừng lại hỏi ở những điểm khó đảo ngược.

Nền tảng là [Claude Code Game Studios](docs/WORKFLOW-GUIDE.md) **v1.3.0** (MIT, xem `LICENSE`). Repo này đi riêng, không theo dõi repo template nữa.

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `CLAUDE.md` | Điểm vào cho agent: protocol, Studio Rules |
| `design/h5-game-requirements.md` | Yêu cầu chung cho mọi game H5: tính năng, đồ hoạ, feeling, âm thanh, UI, đa ngôn ngữ |
| `docs/portal-requirements.md` | Luật của Poki và CrazyGames: build, SDK, quảng cáo, ảnh và video store |
| `project.yaml` | Cấu hình chính: engine, mode tự động, các category luôn phải hỏi |
| `.claude/agents/` | 49 agent theo vai trò (director, lead, specialist) |
| `.claude/skills/` | Các skill gọi bằng `/tên-skill` |
| `.claude/docs/studio-autonomy-policy.md` | Agent được tự làm gì, khi nào phải hỏi |
| `.claude/docs/parallel-work.md` | Worktree, quyền ghi file, chạy engine song song |
| `production/decisions.md` | Quyết định của bạn, ghi theo ngày, nằm trong repo |
| `production/unconfirmed-adaptations.md` | Các giá trị agent tạm chọn, chờ bạn chốt |
| `.claude/skills/vfx/` + `packages/com.aivfx/` | Skill làm VFX Unity: brief → recipe → build → reviewer độc lập (`vfx-reviewer`) → verify; sinh texture bằng API key tuỳ chọn |
| `src/<game>/` | Mỗi game là một repo git riêng, gắn vào studio bằng git submodule (xem `src/CLAUDE.md`) |

## Mode tự động

Mặc định là `modes.automation: autonomous`. Trong phạm vi bạn đã duyệt, agent tự sửa file, chạy kiểm tra và commit lên nhánh task. Những việc sau thì agent luôn phải hỏi:

- merge hoặc commit vào `main`;
- push, deploy, upload, gửi tin nhắn ra ngoài;
- build bản release khi bạn chưa yêu cầu;
- xóa file ngoài phạm vi task;
- giá trị thiết kế do agent tự đặt: kinh tế, độ khó, art direction, thay VFX, âm thanh, font đang có;
- gọi API bên ngoài, đặc biệt loại tốn tiền;
- đổi phạm vi, đổi schema hoặc template.

Muốn quay lại kiểu hỏi trước mỗi file thì đặt `modes.automation: collaborative`, bằng lệnh `/project-settings` hoặc sửa thẳng `project.yaml`.

Cơ chế chặn:
- Hook `.claude/hooks/guard-main-branch.sh` hỏi trước mọi commit hoặc merge vào `main`.
- Rule `ask` trong `.claude/settings.json` hỏi trước `git push`, `gh pr merge` và `gh release`.

## Bắt đầu

Tạo project mới từ studio rồi gắn repo game vào:

```bash
git clone <studio-url> my-project && cd my-project
git submodule add -b main <game-repo-url> src/<game>
git commit -m "Attach <game>"
```

Clone một project đã có game: `git clone --recurse-submodules <url>`. Nếu game dùng Git LFS, chạy `git lfs install` trước khi clone.

```bash
claude
```

Lần đầu thì gõ `/start`. Muốn làm prototype ngay thì nói "make me a game". Hướng dẫn đầy đủ của framework nằm ở `docs/WORKFLOW-GUIDE.md`.
