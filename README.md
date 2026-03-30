# ODF FileStorage Test

A simple web application to test **OpenShift Data Foundation (ODF)** file storage (CephFS) via a PersistentVolumeClaim.

## What it does

- **Upload** files to PVC-backed storage
- **Generate** test files of arbitrary size to exercise write I/O
- **List** all files with size and modification timestamp
- **Download** files back to verify read I/O
- **Delete** files
- **Storage usage** bar showing capacity, used, and free space
- **/health** endpoint for liveness/readiness probes (checks storage is writable)

## Quick Start on OpenShift

### 1. Create the PVC (CephFS / ODF)

```bash
oc apply -f openshift/pvc.yaml
```

This creates a `1Gi` PVC with `ReadWriteMany` access using the `ocs-storagecluster-cephfs` storage class.

> **Note:** If your ODF installation uses a different storage class name, update
> `storageClassName` in `openshift/pvc.yaml` accordingly.  
> Run `oc get sc` to see available storage classes.

### 2. Build and deploy

```bash
# Create a new build from the Dockerfile
oc new-build --name odf-filestorage-test --binary --strategy docker
oc start-build odf-filestorage-test --from-dir . --follow

# Deploy
oc apply -f openshift/deployment.yaml
oc apply -f openshift/service.yaml
oc apply -f openshift/route.yaml

# Update the Deployment to use the built image
oc set image deployment/odf-filestorage-test \
  app=$(oc get is odf-filestorage-test -o jsonpath='{.status.dockerImageRepository}'):latest
```

### 3. Access the app

```bash
oc get route odf-filestorage-test -o jsonpath='{.spec.host}'
```

Open the URL in your browser.

## Running locally

```bash
pip install -r requirements.txt
mkdir -p /tmp/odf-test-data
STORAGE_PATH=/tmp/odf-test-data python app.py
```

Open [http://localhost:8080](http://localhost:8080).

## Project structure

```
├── app.py                  # Flask application
├── templates/
│   └── index.html          # Web UI
├── requirements.txt        # Python dependencies
├── Dockerfile              # Container image (Python 3.12 + Gunicorn)
└── openshift/
    ├── pvc.yaml            # PersistentVolumeClaim (CephFS RWX)
    ├── deployment.yaml     # Deployment with PVC mount + probes
    ├── service.yaml        # ClusterIP Service
    └── route.yaml          # TLS Route
```

## Configuration

| Environment Variable | Default  | Description                        |
|---------------------|----------|------------------------------------|
| `STORAGE_PATH`      | `/data`  | Directory where files are stored   |
| `PORT`              | `8080`   | Server listen port (dev mode only) |
| `SECRET_KEY`        | built-in | Flask session secret key           |
