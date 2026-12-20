# Runbook: TlsCertificateExpiringSoon / TlsCertificateInvalid

- **Severity:** ticket / page
- **Fires when:** Certificate expires in less than 14 days, or the TLS handshake fails.

## Impact

Browsers refuse the site when the certificate is expired: complete outage for users.

## Diagnose

```bash
echo | openssl s_client -connect erp.anasoufkir.com:443 -servername erp.anasoufkir.com 2>/dev/null | openssl x509 -noout -subject -dates
sudo certbot certificates
systemctl list-timers | grep certbot
sudo journalctl -u certbot --since "-7d" | tail -30
cat /etc/nginx/snippets/erp-tls.conf
```

## Fix

- Renewal failed (port 80 blocked, DNS changed): fix the cause, then `sudo certbot renew` and `sudo systemctl reload nginx`.
- Snippet points to the wrong files (chaos scenario left running): `sudo /opt/erp-ops/chaos/cert-expired.sh stop` or rerun `make ansible-site`.

## Notes

Chaos scenario `cert-expired` reproduces this alert.

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
