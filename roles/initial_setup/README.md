# Role Description

This Ansible role is specifically crafted to set up a newly configured VM or server. It performs several key tasks including the creation of essential directories, installation of necessary packages, and execution of the initial configuration.

Also this role conducts a full system upgrade. This is triggered when the flag file located at `/var/spool/initial.reboot.done` is not found.

To ensure the system is fully updated and configured before any other tasks are performed, it is recommended to execute this role as the first step in a playbook.

The creation of the flag file `/var/spool/initial.reboot.done` is handled by the `initial_reboot` role.

## Default Variables

For a comprehensive understanding of default variables, please refer to the `defaults/main.yml` file.

## Optional APT sources

```yaml
aptEnableContrib: true    # Debian contrib or Ubuntu universe
aptEnableBackports: true  # The current release's official backports/main
```

Both options default to false. The component option uses APT's active Debian
or Ubuntu archive metadata and keeps the configured mirrors and signing options
in `.list` and `.sources` files. It leaves third-party sources alone.

The Backports option reuses a configured official Backports mirror when
available. Otherwise it adds `bestiancode-backports.sources` with the
distribution keyring. Set `aptBackportsMirror` to an official archive mirror
reachable from the host if needed. An unavailable or retired suite fails during
APT refresh and the newly added source is rolled back. These options add sources but do not select Backports packages.
In check mode the source preview uses the existing local APT indexes.

[Debian Backports](https://backports.debian.org/Instructions/) ·
[APT source formats](https://manpages.debian.org/trixie/apt/sources.list.5.en.html)
