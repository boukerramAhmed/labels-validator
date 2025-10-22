


cat ca.crt | base64 -w0


```
curl -k https://<webhook-service>.<namespace>.svc:443/mutate \
  -H "Content-Type: application/json" \
  -d '{
    "apiVersion": "admission.k8s.io/v1",
    "kind": "AdmissionReview",
    "request": {
      "uid": "12345",
      "kind": {"group":"", "version":"v1", "kind":"Pod"},
      "resource": {"group":"", "version":"v1", "resource":"pods"},
      "object": {"metadata": {"name": "mypod", "namespace": "default"}}
    }
  }

```

