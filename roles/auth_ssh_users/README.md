## Default Variables

For a comprehensive understanding of default variables, please refer to the `defaults/main.yml` file.

On RHEL, use `wheel` in inventory for users who need the distribution's
administrator group. On SELinux-enabled hosts, the role restores the file
labels under each user's `.ssh` directory. Define an SELinux file-context
mapping before using a home path outside the standard location.
