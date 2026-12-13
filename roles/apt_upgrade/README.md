# apt_upgrade

Runs a forced, noninteractive APT upgrade on Debian and Ubuntu in three steps.
It refreshes package indexes, runs `apt upgrade`, then runs `apt full-upgrade`.
Package holds and signature checks still apply.

Before changing packages, the role saves `/etc` in a private
`/var/backups/apt-upgrade-*/etc.tar.gz` archive and prints the path. On a
configuration conflict, `dpkg` and `ucf` keep the existing file. Package
scripts can still migrate files or restart services. Full upgrade may remove
packages to resolve dependencies.

Reboot separately. Run `autoremove` after reboot if you want to clean up.
In check mode, APT previews upgrades with the current package indexes.

```yaml
- hosts: debian_hosts
  become: true
  serial: 1
  roles:
    - bestiancode.sysadmin.apt_upgrade
```
