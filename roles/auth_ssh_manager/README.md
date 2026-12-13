# SSH access and hardening

Manages the administrator account, authorized keys and `sshd_config`. Supply
`manager_ssh_keys` in inventory or provision the administrator's
`authorized_keys` first. Empty key variables preserve existing files. If a
previous run installed the former example key, replace it with your own keys.
See [defaults/main.yml](defaults/main.yml) for the account and service settings.

- **Debian and Ubuntu (including 24.04 and 26.04).** Installs or updates
  `openssh-server` using the host's APT sources and package policy. Set
  `sshUpgradePackage: false` to install only if needed. The role handles
  Ubuntu's `ssh.socket` when active.
- **FreeBSD.** Configures the base-system `/usr/sbin/sshd`. Keep it patched
  through [FreeBSD base updates](https://docs.freebsd.org/en/books/handbook/cutting-edge/)
  (`freebsd-update` or pkgbase, as appropriate to the installation). Set
  `sshServiceName: sshd` and the FreeBSD account paths and groups in inventory.

Set `sshUseBackports: true` to enable official Backports if needed and
upgrade OpenSSH server, client, and SFTP together from that suite. This works
when running the SSH role on its own. It keeps existing SSH configuration
during package installation and fails if there is no official Backports build
or switching would downgrade a package. Turning the option off does not
downgrade an installed Backports package. Debian 13 publishes newer OpenSSH
in `trixie-backports/main`. Ubuntu Backports availability depends on the
release. [Debian OpenSSH Backports](https://packages.debian.org/trixie-backports/openssh-server)

The role disables password and keyboard-interactive logins, root login by
default, legacy crypto and forwarding. For services that need a tunnel, add a
scoped exception through `ssh_custom_rules` using `AllowTcpForwarding local`
and `PermitOpen`. Agent, X11 and Unix-socket forwarding have separate settings.

The default KEX policy preserves the installed server's modern algorithms,
including hybrid PQ algorithms where available. To reject classical-only KEX,
set `sshRequirePostQuantumKex: true` after testing admin clients and automated
tunnels. The role selects hybrid algorithms from the installed daemon and fails
if none are available. `ssh -Q kex` lists client support. A fresh
`ssh -vv -o ControlPath=none host` shows the negotiated `kex: algorithm:`.
[OpenSSH post-quantum guidance](https://www.openssh.org/pq.html)

Hybrid KEX protects session keys against later decryption of recorded
traffic. Authentication still uses the configured host and user keys. For
administrators, consider a FIDO2 key (`ssh-keygen -t ed25519-sk`) or a
passphrase-protected key (`ssh-keygen -t ed25519 -a 256`). Key-file KDF rounds
protect the stored key. Keep host-key verification enabled on clients and
limit SSH exposure to trusted networks where possible.

Roll out one host at a time and verify a fresh login before proceeding.
The role validates the candidate with `sshd -t`, backs up the old config,
and restarts SSH after changes. To restore access via console, copy the backup
over `/etc/ssh/sshd_config`, validate it, and restart SSH.
