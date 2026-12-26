"""Launch reviewed candidates without disabling the Chromium sandbox.

GitHub's Ubuntu runners package stable Chrome at the distribution-approved
path. Use that channel in Actions rather than Playwright's downloaded binary,
whose user-namespace sandbox can be denied by Ubuntu's AppArmor policy.
No fallback to an unsandboxed browser: an unavailable channel fails the test.
Local QA retains the installed Playwright Chromium or its explicit QA path.
"""
import os


def launch(pw, *, inspect_command_line=False, disable_gpu=False):
    options = {"args": ["--enable-automation"]} if inspect_command_line else {}
    if disable_gpu is True:
        options.setdefault("args", []).append("--disable-gpu")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return pw.chromium.launch(channel="chrome", chromium_sandbox=True, **options)
    executable = os.getenv("PLAYBED_CHROMIUM") or os.getenv("CHROMIUM_PATH")
    if executable:
        options["executable_path"] = executable
    return pw.chromium.launch(**options, chromium_sandbox=True)
