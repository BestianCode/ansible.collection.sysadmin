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
starts cron where needed. By default, the reboot happens when cron runs the entry.

## Slack notification

Set `scheduled_reboot_slack_webhook` to an
[Incoming Webhook URL](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/).
Store the URL in Ansible Vault.

```yaml
scheduled_reboot_slack_webhook: "{{ vault_scheduled_reboot_slack_webhook }}"
scheduled_reboot_slack_delay_minutes: 5
```

With a webhook configured, the cron time is the start of the warning period.
The role schedules the reboot for five minutes later by default and posts the
hostname and planned UTC time to the webhook's channel. If Slack is unavailable,
the reboot still goes ahead. An empty webhook restores immediate reboots.
