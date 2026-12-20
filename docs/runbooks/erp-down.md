# Runbook: ErpDown

- **Severity:** page
- **Fires when:** The blackbox probe cannot get HTTP 200 from `https://<fqdn>/web/health` for 2 minutes.

## Impact

Users cannot reach the ERP. The SLO burns at the maximum rate.

## Diagnose

```bash
curl -sv https://erp.anasoufkir.com/web/health
ssh deploy@erp-vps
sudo docker ps --filter name=erp
sudo docker logs --tail 100 erp
curl -s http://127.0.0.1:8069/web/health
sudo systemctl status nginx
sudo tail -n 50 /var/log/nginx/erp_error.log
test -f /opt/erp/state/maintenance && echo "maintenance flag present"
```

## Fix

- Container stopped or unhealthy: `sudo docker start erp`, then read the logs for the root cause.
- Maintenance flag left by an interrupted release: check `/var/log/erp-release.log`, then `make rollback` or remove the flag.
- Nginx down: `sudo nginx -t` then `sudo systemctl restart nginx`.
- TLS failure: see [tls-certificate](tls-certificate.md).
- Database down: see [postgres-down](postgres-down.md).

## Notes

Ask the AIOps module: `sudo aiops diagnose --since 15m` (recommendations only).

---
Every action is manual. After the incident, write a post-mortem if users were impacted ([template](../postmortems/TEMPLATE.md)).
