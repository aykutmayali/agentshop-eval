"""Consent gate that blocks live store requests until the operator confirms ownership.

The tool must never scan a store the user does not own or that has not
explicitly consented. Offline fixture runs skip the gate because they never
leave the local machine.
"""

from __future__ import annotations


class ConsentError(RuntimeError):
    """Raised when a live run is requested without ownership or consent."""


CONSENT_HELP = (
    "Live requests are blocked until you confirm that you own this store or "
    "have explicit consent to test it. Pass --i-own-or-have-consent or set "
    "consent.i_own_or_have_consent: true in the config. Offline fixture mode "
    "does not need this flag."
)


def require_consent(*, mode: str, cli_flag: bool, config_flag: bool) -> None:
    """Refuse live work unless consent is present on the CLI or in config.

    Offline mode is allowed without the flag because the mock server and
    fixtures are local. Any other mode is treated as a live request.
    """
    if mode == "offline":
        return
    if cli_flag or config_flag:
        return
    raise ConsentError(CONSENT_HELP)
