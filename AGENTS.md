# Maintainer Instructions

- Treat the repository files as the source of truth for the installed skill runtime.
- Run `python3 scripts/sync_skill_runtime.py --check` before committing runtime changes.
- Default installs link `~/.agents/skills/social-video-downloader` to this checkout. Run `python3 scripts/sync_skill_runtime.py --install` for first setup or to refresh a copy. Use `--target-root` for isolated CI copies. Never edit the installed runtime directly.
- Run the checks documented in `CONTRIBUTING.md` before pushing.
