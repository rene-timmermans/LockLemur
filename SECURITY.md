# Security

## Report a vulnerability

Please do not open a public issue. Use **Report a vulnerability** on the
[Security tab](https://github.com/rene-timmermans/LockLemur/security/advisories/new).
Describe the version, the desktop and the steps. Leave out the Bluetooth addresses of your own devices.

Only the [latest release](https://github.com/rene-timmermans/LockLemur/releases/latest) receives fixes.

## Check a download

Every release carries a signed statement of the workflow and commit that built it:

```sh
gh attestation verify FILE --repo rene-timmermans/LockLemur
```

`SHA256SUMS` in each release detects damaged downloads: `sha256sum --ignore-missing -c SHA256SUMS`.

## Good to know

- LockLemur is a safety net. Keep locking the computer yourself and keep the automatic screen lock on.
- LockLemur never unlocks. The phone is recognized by its Bluetooth address only. Somebody who imitates that
  address can prevent a lock, but cannot unlock the computer.
- Nothing happens while Bluetooth is off, or until the phone has been near once.
- The application runs without administrator rights and makes no network connections. The history stays in
  `~/.local/state/locklemur`.
