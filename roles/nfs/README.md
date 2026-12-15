# nfs

Installs `nfs-kernel-server` on Debian/Ubuntu and manages `/etc/exports`. Run with `become: true`.

```yaml
- hosts: nfs_servers
  become: true
  roles:
    - role: nfs
      vars:
        nfs_exports:
          - mount: /srv/share
            nfs: "192.0.2.10(rw,sync,root_squash,no_subtree_check)"
```

Create the export directory with the desired ownership and permissions before running the role. The optional `directories_to_create_nfs` list creates directories as `root:root` with mode `0777`. For ZFS, mount the dataset first; you can also declare its export directly with `mount` and `nfs` in `zfs_datasets`.

The role replaces `/etc/exports`, so include every export that should remain in that file. It rejects empty output and reloads NFS when the file changes. If reload fails, it attempts to restore and reapply the previous configuration.
