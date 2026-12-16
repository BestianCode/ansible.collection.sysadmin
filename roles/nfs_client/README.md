# nfs_client

Installs `nfs-common` on Debian and Ubuntu or `nfs-utils` on RHEL. Mounts
NFS shares with NFSv4.1 and persists them in `/etc/fstab`.

Requires the `ansible.posix` collection (`ansible-galaxy collection install ansible.posix`). The server must already export the share to the client. Run with `become: true`.

```yaml
- hosts: nfs_clients
  become: true
  roles:
    - role: nfs_client
      vars:
        nfs_mounts:
          - src: "192.0.2.20:/srv/share"
            path: /mnt/share
```

Each `nfs_mounts` entry takes a server export (`src`) and a local mount point (`path`).
