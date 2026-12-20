# Scheduled reboot

Schedules an unconditional reboot on FreeBSD, Debian 13 or later, and Ubuntu.
The default is daily at 04:00 in the host's local time.

```yaml
- hosts: reboot_hosts
  become: true
  roles:
    - role: bestiancode.sysadmin.scheduled_reboot
      vars:
        scheduled_reboot_schedule: "30 3 * * 1-4"  # Monday through Thursday at 03:30
```

Set `scheduled_reboot_schedule` to a quoted five-field numeric cron expression.
Set `scheduled_reboot_enabled: false` to remove the role's cron entry.
The role writes `/etc/cron.d/bestiancode-scheduled-reboot`. It installs and
starts cron where needed. The reboot happens when cron runs the entry.
