#!/usr/bin/env bash
cd ~/medledger-lab 2>/dev/null || true
docker compose down -v 2>/dev/null || true
docker rm -f stepca keycloak opa falco 2>/dev/null || true
docker volume rm stepca_data trivy-cache 2>/dev/null || true
sudo nft delete table inet medledger 2>/dev/null || true
docker image rm medledger/records-api:1.0 2>/dev/null || true
exit 0
