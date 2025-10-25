





# Labels Mutator Webhook

This project implements a Kubernetes admission webhook that automatically modifies Kubernetes resource labels according to predefined rules.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Installing cert-manager](#installing-cert-manager)
  - [Installing the webhook](#installing-the-webhook)
- [Configuration](#configuration)
- [Usage](#usage)
- [Architecture](#architecture)
- [Development](#development)

## Prerequisites

- Kubernetes cluster v1.16+
- Helm v3+
- kubectl configured for your cluster
- cert-manager v1.19.1+

## Installation

### Installing cert-manager

cert-manager is required to manage TLS certificates for the webhook. Install it using the following command:

```bash
helm install --debug cert-manager oci://quay.io/jetstack/charts/cert-manager \
  --version v1.19.1 \
  --namespace cert-manager \
  --create-namespace \
  --set crds.enabled=true
```

### Installing the webhook

1. Clone the repository:
```bash
git clone https://github.com/boukerramAhmed/labels-validator.git
cd labels-validator
```

2. Install the webhook using Helm:
```bash
helm install labels-mutator ./k8s/label-validator-chart
```

## Configuration

The webhook can be configured through the Helm chart's `values.yaml` file. Here are the main parameters:

```yaml
webhookConfig:
  - name: LABEL_SUFFIX
    value: "foo"
  - name: LABEL_PREFIX
    value: "bar"
  - name: LABELS_TO_ADD
    value: "{'team': 'dev'}"

# TLS Certificate Configuration
volumes:
  certificates:
    enabled: true
    name: tls-certs
    mountPath: /app/certs
    secretName: tls
    readOnly: true
```

### Available Parameters

| Parameter | Description | Default Value |
|-----------|-------------|---------------|
| `LABEL_SUFFIX` | Suffix to add to labels | `foo` |
| `LABEL_PREFIX` | Prefix to add to labels | `bar` |
| `LABELS_TO_ADD` | Additional labels to add (JSON format) | `{'team': 'dev'}` |

## Usage

Once installed, the webhook will automatically intercept resource creation/modification requests and add/modify labels according to the configuration.

Usage example:

```bash
# Create a test pod
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: test-pod
  labels:
    app: myapp
spec:
  containers:
  - name: nginx
    image: nginx
EOF
```

Labels will be automatically modified according to the webhook configuration.

## Architecture

The webhook uses the following architecture:
- FastAPI for the web server
- cert-manager for TLS certificate management
- Helm for deployment
- Kubernetes Admission Webhook for request interception

## Development

To contribute to development:

1. Set up the development environment:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Run tests:
```bash
pytest
```

3. Build and push Docker image:
```bash
docker build -t your-registry/labels-mutator:tag .
docker push your-registry/labels-mutator:tag
```

## License

This project is licensed under the MIT License.

