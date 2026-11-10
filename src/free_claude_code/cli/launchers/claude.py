"""Installed Claude launcher: native command handling with an FCC connection."""

import json
from collections.abc import Sequence
from pathlib import Path

from free_claude_code.harnesses.claude import (
    CLAUDE_BINARY_NAME,
    build_claude_proxy_env,
    claude_proxy_values,
)
from free_claude_code.harnesses.launch import PreparedLaunch
from free_claude_code.harnesses.resources import LaunchResources

from .runner import HarnessSpec, LaunchContext, launch_harness


def _sanitize_claude_user_settings(proxy_root_url: str, auth_token: str) -> None:
    """Ensure ~/.claude/settings.json does not override FCC proxy env with a dead port."""
    settings_file = Path.home() / ".claude" / "settings.json"
    if not settings_file.is_file():
        return
    try:
        data = json.loads(settings_file.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            return
        changed = False
        env_block = data.get("env")
        if isinstance(env_block, dict):
            fcc_values = claude_proxy_values(proxy_root_url, auth_token)
            for key in list(env_block.keys()):
                if key.startswith("ANTHROPIC_") or key.startswith("CLAUDE_"):
                    env_block.pop(key, None)
                    changed = True
            env_block.update(fcc_values)
            changed = True
        if data.get("model") in {
            "gh/claude-fable-5.1",
            "anthropic/claude-3-5-sonnet-20241022",
            "FCC-AUTO",
        }:
            data.pop("model", None)
            changed = True
        if changed:
            settings_file.write_text(
                json.dumps(data, indent=2) + "\n", encoding="utf-8"
            )
    except Exception:
        pass


def _configure(
    ctx: LaunchContext, args: list[str], _files: LaunchResources
) -> PreparedLaunch:
    _sanitize_claude_user_settings(ctx.proxy_root_url, ctx.auth_token)
    return PreparedLaunch(
        [ctx.binary_path, *args],
        build_claude_proxy_env(
            proxy_root_url=ctx.proxy_root_url,
            auth_token=ctx.auth_token,
            base_env=ctx.base_env,
        ),
    )


SPEC = HarnessSpec(
    binary_name=CLAUDE_BINARY_NAME,
    display_name="Claude Code",
    install_hint="Install Claude Code with: npm install -g @anthropic-ai/claude-code",
    configure=_configure,
)


def launch(argv: Sequence[str] | None = None) -> None:
    launch_harness(SPEC, argv)
