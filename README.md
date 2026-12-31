# Kubernetes Classroom Demo (Python Flask)

A simple, beginner-friendly **Python Flask** web application designed for teaching core **Kubernetes** concepts live in class using **Docker Desktop Kubernetes**.

Open it in a browser at `http://localhost:8080` and let students *see* load balancing, Pod identity, ConfigMaps, scaling, self-healing, and rolling updates in real time.

> **Using this for the next class (Helm + Prometheus + Grafana)?**
> Keep everything in **Part 1** below as-is — once students finish Kubernetes, jump straight to **[Part 2: Adding Real-World Monitoring (Helm + Prometheus + Grafana)](#part-2-adding-real-world-monitoring-helm--prometheus--grafana)** further down in this file.

---

## Concepts This Demo Teaches

| Kubernetes Concept | File | What Students See |
| :--- | :--- | :--- |
| **Container / Image** | `Dockerfile`, `requirements.txt`, `app.py` | Flask + Gunicorn packaged into a portable image running as a non-root user. |
| **Pod & Downward API** | `k8s/deployment.yaml` | Each Pod displays its own `POD_NAME`, `POD_IP`, `NODE_NAME`, `NAMESPACE`, unique color badge, and per-Pod request counter. |
| **Deployment & Replicas** | `k8s/deployment.yaml` | Keeps **3 identical Pods** running at all times (`replicas: 3`). |
| **Service & Load Balancing** | `k8s/service.yaml` | Single stable URL (`http://localhost:8080`) that distributes requests across all 3 healthy Pods. |
| **ConfigMap** | `k8s/configmap.yaml` | Title, welcome message, version, and banner color live outside the code and can change without rebuilding the image. |
| **Liveness & Readiness Probes** | `app.py` (`/healthz`, `/readyz`), `k8s/deployment.yaml` | Kubernetes checks whether each Pod is alive and ready before sending traffic. |
| **Self-Healing** | **Simulate Pod Crash** button or `kubectl delete pod` | Kubernetes automatically restarts crashed Pods or replaces deleted ones while the other Pods keep serving traffic. |
| **Scaling & Rolling Updates** | `kubectl scale` / `kubectl rollout` | Add/remove Pods or release `v2.0` with zero downtime — and roll back instantly. |

---

## Architecture

```text
  Browser (http://localhost:8080)
                |
                v
  +-----------------------------+
  |  Service: flask-demo-service|  (type: LoadBalancer, port 8080 -> 5000)
  +-----------------------------+
       |          |          |
       v          v          v
   +-------+  +-------+  +-------+
   | Pod 1 |  | Pod 2 |  | Pod 3 |  <-- Managed by Deployment (replicas: 3)
   | Flask |  | Flask |  | Flask |      Config loaded from ConfigMap
   +-------+  +-------+  +-------+
```

---

## Project Structure

```text
k8s-localhost/
├── app.py                   # Flask app with UI, /api/info, /healthz, /readyz, /crash (+ /metrics for Part 2)
├── templates/
│   └── index.html           # Classroom-friendly dashboard (no external CDNs needed)
├── requirements.txt         # Flask + Gunicorn (+ prometheus-client for Part 2)
├── Dockerfile               # Container image build instructions
├── .dockerignore            # Keeps Docker build context small and clean
├── k8s/
│   ├── configmap.yaml       # External app configuration
│   ├── deployment.yaml      # 3 replicas, Downward API, probes, resource limits
│   ├── service.yaml         # Exposes app at http://localhost:8080
│   └── monitoring/          # (Part 2) Connects to Helm kube-prometheus-stack
│       ├── servicemonitor.yaml
│       ├── prometheusrule.yaml
│       └── grafana-dashboard-configmap.yaml
├── helm/
│   └── kube-prometheus-stack-values.yaml  # (Part 2) Helm values for fresh installs
└── README.md                # Step-by-step classroom execution guide
```

---

## Prerequisites

Open **PowerShell** in this project folder and verify Docker and Kubernetes are running:

```powershell
docker --version
kubectl version --client
kubectl config current-context
kubectl get nodes
```

Expected output:
- `current-context` shows `docker-desktop`
- `kubectl get nodes` shows `Ready`

> **Note:** All commands below use **Windows PowerShell** syntax.

---

## Step-by-Step Execution

### Optional Step 0: Run Flask Locally (Before Docker & Kubernetes)

If you want to show students the plain Python app first:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000` in your browser, notice it says `Local Python` / `local-machine`, then press `Ctrl + C` to stop it.

---

### Step 1: Build the Docker Image

From the `k8s-localhost` directory:

```powershell
docker build -t flask-k8s-demo:v1 .
```

Verify the image was created:

```powershell
docker images flask-k8s-demo
```

> **If using Docker Desktop Kubernetes:** The cluster automatically sees images built with `docker build`. No Docker Hub push is required because `k8s/deployment.yaml` sets `imagePullPolicy: IfNotPresent`.

---

### Step 2: Deploy to Kubernetes

Apply all three YAML manifests in the `k8s/` folder at once:

```powershell
kubectl apply -f k8s/
```

Expected output:

```text
configmap/flask-demo-config created
deployment.apps/flask-demo-deployment created
service/flask-demo-service created
```

*(Tip for class: you can also apply them one by one — `configmap.yaml`, then `deployment.yaml`, then `service.yaml` — while explaining each file. Note: `kubectl apply -f k8s/` skips the `k8s/monitoring/` subfolder, which is used later in Part 2.)*

---

### Step 3: Verify Everything Is Running

Wait for the Deployment rollout to finish, then inspect all resources:

```powershell
kubectl rollout status deployment/flask-demo-deployment
kubectl get all
kubectl get configmap flask-demo-config
```

You should see:
- **1 Deployment** (`flask-demo-deployment`) with `3/3` ready
- **1 ReplicaSet** managing the Pods
- **3 Pods** in `Running` state (`1/1` READY)
- **1 Service** (`flask-demo-service`) with `PORT(S)` showing `8080:.../TCP`

---

### Step 4: Open the App in Your Browser

Visit:

**http://localhost:8080**

> **Fallback (if `localhost:8080` does not open or port 8080 is busy):**
> Run port-forwarding in a terminal (and keep it open):
> ```powershell
> kubectl port-forward service/flask-demo-service 8081:8080
> ```
> Then open **http://localhost:8081**.

You can also test the JSON endpoint or health endpoints directly:

```powershell
Invoke-RestMethod http://localhost:8080/api/info
Invoke-RestMethod http://localhost:8080/healthz
Invoke-RestMethod http://localhost:8080/readyz
```

---

## Step 5: Live Classroom Demos

### Demo 1: Load Balancing Across Pods

1. In the browser, click **Start Auto-Hit (1s)** or **Send 10 Requests** (or press `F5` repeatedly).
2. Watch the **Pod name**, **Pod color dot**, **Pod IP**, and **Live Load Balancing Tracker** switch between all **3 Pods**.
3. Notice each Pod keeps its own separate **Requests served by this Pod** counter!
4. Optional terminal view:

```powershell
1..12 | ForEach-Object {
  $res = Invoke-RestMethod http://localhost:8080/api/info
  Write-Host ("#{0:D2} -> {1} (count={2}, version={3})" -f $_, $res.pod_name, $res.request_count, $res.app_version)
}
```

> Why does every browser refresh jump Pods reliably? In `app.py`, responses include `Connection: close`, which forces a new TCP connection per request so Kubernetes `kube-proxy` distributes traffic cleanly across Pods.

---

### Demo 2: Scaling Up & Down

Keep the browser tab open with **Start Auto-Hit (1s)** running, then scale from **3** to **5** Pods:

```powershell
kubectl scale deployment flask-demo-deployment --replicas=5
kubectl get pods -w
```

Press `Ctrl + C` once all 5 Pods show `Running`. Point out the **2 new Pod names/colors** appearing in the browser automatically!

Scale back down to **3** Pods:

```powershell
kubectl scale deployment flask-demo-deployment --replicas=3
kubectl get pods
```

---

### Demo 3: Self-Healing (Crash or Delete a Pod)

Open a second PowerShell window to watch Pods live:

```powershell
kubectl get pods -w
```

**Option A — Crash from the browser:**
1. Click **Simulate Pod Crash** in the browser and confirm.
2. Watch the crashed Pod's `RESTARTS` column increment to `1` while Kubernetes automatically brings the container back up!
3. Meanwhile, keep clicking **Refresh** — the other 2 Pods keep answering with zero downtime.

**Option B — Delete a Pod manually:**
1. Copy one Pod name from `kubectl get pods` and delete it:
   ```powershell
   kubectl delete pod <pod-name>
   ```
2. Watch Kubernetes immediately detect only 2/3 Pods are running and create a **brand-new replacement Pod** (with a new suffix and reset request counter).

*(Note: The `/crash` endpoint is strictly for local classroom demonstrations.)*

---

### Demo 4: Update Configuration Without Rebuilding the Image (ConfigMap)

1. Open `k8s/configmap.yaml` and change these values:
   - `APP_VERSION: "v2.0"`
   - `BANNER_COLOR: "#059669"` (green instead of blue)
   - `WELCOME_MESSAGE: "Updated via ConfigMap with zero downtime!"`
2. Apply the updated ConfigMap and trigger a rolling restart:
   ```powershell
   kubectl apply -f k8s/configmap.yaml
   kubectl rollout restart deployment/flask-demo-deployment
   kubectl rollout status deployment/flask-demo-deployment
   ```
3. Watch the browser header turn from **blue (`v1.0`)** to **green (`v2.0`)** while requests continue to be served!

To revert the ConfigMap back to `v1.0`, change the values back in `k8s/configmap.yaml` and run:

```powershell
kubectl apply -f k8s/configmap.yaml
kubectl rollout restart deployment/flask-demo-deployment
kubectl rollout status deployment/flask-demo-deployment
```

*(Bonus tip: `kubectl rollout undo deployment/flask-demo-deployment` rolls back **Deployment spec changes** like container image versions — for example after updating from `flask-k8s-demo:v1` to `:v2` — not external ConfigMap data.)*

---

### Demo 5: Inspect Logs & Inside a Container

View logs from one Pod:

```powershell
kubectl logs <pod-name>
```

Stream logs from all Pods matching the app label:

```powershell
kubectl logs -l app=flask-k8s-demo --tail=20 -f
```

Inspect events, probes, env vars, and status of a Pod:

```powershell
kubectl describe pod <pod-name>
```

Open a shell inside a running Pod (type `exit` to leave):

```powershell
kubectl exec -it <pod-name> -- /bin/sh
```

---

## Step 6: Clean Up After Class

*(Wait until after **Part 2** if you are going to demonstrate Prometheus & Grafana next!)*

Delete all Kubernetes resources created by this demo:

```powershell
kubectl delete -f k8s/
```

Verify they are gone:

```powershell
kubectl get all
```

Optionally remove the local Docker image:

```powershell
docker rmi flask-k8s-demo:v1
```

---

## Troubleshooting

- **Browser shows nothing on `http://localhost:8080`:**
  Run `kubectl get svc flask-demo-service`. If `EXTERNAL-IP` stays `<pending>` or another app already uses port 8080, use port-forwarding:
  ```powershell
  kubectl port-forward service/flask-demo-service 8081:8080
  ```
  and open `http://localhost:8081`.
- **Pod status is `ImagePullBackOff` or `ErrImagePull`:**
  Confirm you ran `docker build -t flask-k8s-demo:v1 .` with the exact tag `v1`, and confirm `kubectl config current-context` is `docker-desktop`. If you use a standalone `kind` or `minikube` cluster instead, load the local image first (`kind load docker-image flask-k8s-demo:v1` or `minikube image load flask-k8s-demo:v1`).
- **Docker build fails or hangs:**
  Make sure Docker Desktop is running and your computer has internet access the first time to pull `python:3.12-slim` and install `Flask` and `gunicorn`.
- **Need to start completely fresh:**
  ```powershell
  kubectl delete -f k8s/
  docker build -t flask-k8s-demo:v1 .
  kubectl apply -f k8s/
  ```

---
---

# Part 2: Adding Real-World Monitoring (Helm + Prometheus + Grafana)

> **Start here if students already finished Part 1 above!**
> Everything below keeps your existing Kubernetes deployment running and shows how real companies install **`prometheus-community/kube-prometheus-stack`** with **Helm** and then **connect** an app to it using standard Kubernetes objects:
> - `ServiceMonitor` — tells Prometheus Operator *what* to scrape
> - `PrometheusRule` — adds real *alerting rules*
> - `ConfigMap` (`grafana_dashboard: "1"`) — Grafana's sidecar *auto-imports* the dashboard

## How Part 2 Connects to Part 1

```text
                PLATFORM TEAM (monitoring namespace — installed via Helm)
  +------------------------------------------------------------------------+
  |  kube-prometheus-stack                                                 |
  |                                                                        |
  |  [Prometheus Operator] <--- watches ---> ServiceMonitor + PrometheusRule
  |            |                                       ^                   |
  |            v                                       |                   |
  |       [Prometheus] ---- scrapes /metrics (10s) ----+                   |
  |       (port 9090)       from EVERY Flask Pod       |                   |
  |            ^                                       |                   |
  |            | PromQL                                |                   |
  |        [Grafana] <--- auto-loads ConfigMap --------+                   |
  |       (port 3000)     (label: grafana_dashboard=1)                     |
  |            ^                                                           |
  |            +-- also gets cluster metrics from kube-state-metrics       |
  |                and kubelet/cAdvisor (restarts, memory, CPU)            |
  +------------------------------------------------------------------------+
                                 |
                                 | scrapes targetPort 5000 (/metrics)
                                 v
                  APP TEAM (default namespace — from Part 1)
                [Service: flask-demo-service (port 8080 -> 5000)]
                      |                 |                 |
                      v                 v                 v
                 +---------+       +---------+       +---------+
                 |  Pod 1  |       |  Pod 2  |       |  Pod 3  |
                 |  Flask  |       |  Flask  |       |  Flask  |
                 +---------+       +---------+       +---------+
```

---

## What Was Added to the Part 1 App (For `/metrics`)

Only 3 tiny additions were made to the morning app code so Prometheus can scrape real metrics:
1. `requirements.txt` — added `prometheus-client>=0.21,<1`.
2. `app.py` — added `GET /metrics` and 4 metrics (`flask_demo_http_requests_total`, `flask_demo_http_request_duration_seconds`, `flask_demo_crash_triggers_total`, `flask_demo_app_info`). Probes (`/healthz`, `/readyz`, `/metrics`) are excluded from the request counter so graphs show only real clicks.
3. `templates/index.html` — added a clickable `/metrics` link in the footer.

> **If you already built & deployed the morning image before these lines existed**, rebuild and restart once so the running Pods serve `/metrics`:
> ```powershell
> docker build -t flask-k8s-demo:v1 .
> kubectl rollout restart deployment/flask-demo-deployment
> kubectl rollout status deployment/flask-demo-deployment
> ```
> Test `http://localhost:8080/metrics` — you should see plain-text Prometheus metrics!

---

## Step 7: Download & Install Helm

Official install guide: https://helm.sh/docs/intro/install/

- **Windows (recommended — PowerShell):**
  ```powershell
  winget install Helm.Helm
  ```
  *(Alternatives: `choco install kubernetes-helm` or `scoop install helm`)*

- **Windows without admin rights (no `winget`):**
  1. Download the `windows-amd64` `.zip` from https://github.com/helm/helm/releases
  2. Unzip it and place `helm.exe` in any folder (even this project folder).
  3. Run `.\helm.exe version` (Helm is just a single executable — no installer needed).

- **macOS (Homebrew):**
  ```bash
  brew install helm
  ```

- **Linux:**
  - Ubuntu/Debian: `sudo snap install helm --classic`
  - Fedora: `sudo dnf install helm`
  - Script (Helm 3 / Helm 4): see https://helm.sh/docs/intro/install/

Close and reopen PowerShell, then verify:

```powershell
helm version
```

> **No Helm on locked-down lab PCs?** Helm is only a client tool on your laptop — nothing named "Helm" runs inside Kubernetes. On a shared class cluster, only the instructor runs `helm install` once; students only need `kubectl`. On separate clusters without Helm, someone with Helm can render plain YAML using:
> ```powershell
> helm template monitoring prometheus-community/kube-prometheus-stack -n monitoring -f helm/kube-prometheus-stack-values.yaml > kube-prom-rendered.yaml
> ```

> **Classroom Hardware & Wi-Fi Tip:** Docker Desktop + Kubernetes + `kube-prometheus-stack` uses roughly **4–6 GB RAM** (16 GB is smooth; on 8 GB laptops close heavy apps first). Ask students to install Helm and run `helm install` **before class** so 30 laptops don't stall pulling images on classroom Wi-Fi at once.

---

## Step 8: Install `kube-prometheus-stack` Using Helm

First check if it is **already installed** on your cluster:

```powershell
helm list -n monitoring
kubectl get pods -n monitoring
```

- **Option A — Already installed (you see `monitoring` / `kube-prometheus-stack`):**
  Skip straight to **Step 9**! *(No need to reinstall or modify your existing Helm release.)*

- **Option B — Fresh installation (for students' PCs):**
  Add the official Prometheus Community Helm repository and install using `helm/kube-prometheus-stack-values.yaml`:

  ```powershell
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
  helm repo update

  helm install monitoring prometheus-community/kube-prometheus-stack `
    -n monitoring `
    --create-namespace `
    -f helm/kube-prometheus-stack-values.yaml
  ```

  Wait until all monitoring Pods are running (first download takes 2–4 minutes):

  ```powershell
  kubectl get pods -n monitoring -w
  ```

  Press `Ctrl + C` once Pods show `Running`.

---

## Step 9: Connect Your Running Flask App to Helm Prometheus & Grafana

### 9.1 Apply the Connection Manifests

```powershell
kubectl apply -f k8s/monitoring/
```

Expected output:

```text
configmap/flask-demo-grafana-dashboard created
prometheusrule.monitoring.coreos.com/flask-demo-alerts created
servicemonitor.monitoring.coreos.com/flask-demo-servicemonitor created
```

Verify Prometheus Operator picked them up:

```powershell
kubectl get servicemonitor,prometheusrule -n monitoring
```

> **Important Real-World Detail (`release: monitoring`):**
> `servicemonitor.yaml` and `prometheusrule.yaml` carry the label `release: monitoring` because `kube-prometheus-stack` defaults to watching only resources matching its Helm release name. If your Helm release has a different name (check `helm list -n monitoring`), update `release:` in both files to match!

### 9.2 Open Helm Prometheus (Targets, Alerts & PromQL)

Open a **new PowerShell window** and keep it open:

```powershell
kubectl port-forward svc/monitoring-kube-prometheus-prometheus -n monitoring 9090:9090
```

1. Open **http://localhost:9090/targets**
2. Find **`serviceMonitor/monitoring/flask-demo-servicemonitor/0`** — wait ~15–30 seconds and you should see **3/3 green `UP`** targets (one per Flask Pod; Prometheus scrapes `targetPort: 5000` directly!).
3. Open **http://localhost:9090/alerts** — you will see `FlaskDemoPodDown` and `FlaskDemoHighRestarts`.
4. Open **http://localhost:9090/graph** and try these PromQL queries:
   ```promql
   # App health (from ServiceMonitor)
   up{service="flask-demo-service"}

   # Requests per second per Pod (custom app metric)
   sum by (pod) (rate(flask_demo_http_requests_total[1m]))

   # Pod restarts (real kube-state-metrics cluster metric)
   sum(kube_pod_container_status_restarts_total{namespace="default", pod=~"flask-demo-deployment-.*"})
   ```

### 9.3 Get the Real Grafana Admin Password

If installed fresh with `helm/kube-prometheus-stack-values.yaml`, the password is `admin`.
If `monitoring` was already installed (or to check the live secret), decode it with PowerShell:

```powershell
[System.Text.Encoding]::UTF8.GetString(
  [System.Convert]::FromBase64String(
    (kubectl get secret monitoring-grafana -n monitoring -o jsonpath="{.data.admin-password}")
  )
)
```

*(Username is `admin`. The chart's default password is usually `prom-operator` unless overridden.)*

### 9.4 Open Helm Grafana & View the Auto-Loaded Dashboard

Open **another PowerShell window** and keep it open:

```powershell
kubectl port-forward svc/monitoring-grafana -n monitoring 3000:80
```

1. Open **http://localhost:3000** and log in as `admin` with the password from Step 9.3.
2. Go to **☰ Menu → Dashboards → Kubernetes Flask Demo (kube-prometheus-stack)**.
   *(No manual import needed! Grafana's sidecar detected `grafana_dashboard: "1"` on `flask-demo-grafana-dashboard` and loaded it automatically.)*
3. Click **Start Auto-Hit (1s)** or **Send 10 Requests** in the Flask app (`http://localhost:8080`) and wait ~10–20 seconds to watch both custom app metrics and real Kubernetes metrics (`kube-state-metrics` Pod restarts and `cAdvisor` Pod memory) move live!

---

## Step 10: Live Monitoring Classroom Demos

- **Load Balancing in Grafana:** Click **Start Auto-Hit (1s)** in Flask and watch **Total Requests Handled by Each Pod** grow across all 3 bars.
- **Scaling & Firing a Real Alert (`3 → 5 → 2 → 3`):**
  1. `kubectl scale deployment flask-demo-deployment --replicas=5` → Prometheus auto-discovers **5/5 `UP` targets** and Grafana updates to **5 Running Flask Pods**.
  2. `kubectl scale deployment flask-demo-deployment --replicas=2` → wait 30–45s and open **http://localhost:9090/alerts** to watch **`FlaskDemoPodDown`** turn **PENDING → FIRING**.
  3. `kubectl scale deployment flask-demo-deployment --replicas=3` → watch the alert resolve automatically!
- **Self-Healing + `kube-state-metrics` + Crash Alert:**
  Click **Simulate Pod Crash** in Flask while running `kubectl get pods -w`. Watch **both** **App Crash Triggers** (app metric) and **Pod Restarts (`kube-state-metrics`)** jump to `1`, and watch **`FlaskDemoHighRestarts`** fire in Prometheus!

---

## Step 11: Clean Up Part 2 (Monitoring)

Remove only our connection manifests (**keeps your Helm `kube-prometheus-stack` running**):

```powershell
kubectl delete -f k8s/monitoring/
```

*(Only if you want to completely uninstall Helm `kube-prometheus-stack` too:)*

```powershell
helm uninstall monitoring -n monitoring
kubectl delete namespace monitoring
```

---

## Why Every File Is Important

### Application & Container Files (Part 1)

| File | Why It Is Important | What Breaks Without It |
| :--- | :--- | :--- |
| `app.py` | Flask web app serving UI (`/`), JSON (`/api/info`), probes (`/healthz`, `/readyz`), and Prometheus metrics (`/metrics`). | Nothing runs; probes and Prometheus scrapes have no endpoints. |
| `templates/index.html` | Browser dashboard HTML/CSS/JS (works offline, no external CDNs). | `GET /` fails with `TemplateNotFound`. |
| `requirements.txt` | Pins `Flask`, `gunicorn`, and `prometheus-client` consistently for local runs and Docker builds. | Container fails with `ModuleNotFoundError`. |
| `Dockerfile` | Recipe that packages Python, dependencies, and app code into a non-root container image. | Cannot run `docker build` or deploy to Kubernetes. |
| `.dockerignore` | Excludes `.venv/`, `.git/`, `k8s/`, and docs from the Docker build context. | Slower builds, larger images, or accidental files copied into the image. |

### Kubernetes App Manifests (`k8s/`, Part 1)

| File | Why It Is Important | What Breaks Without It |
| :--- | :--- | :--- |
| `k8s/configmap.yaml` | Keeps non-secret config (`APP_VERSION`, message, banner color) outside the code so updates need no image rebuild. | Pods fail with `CreateContainerConfigError`. |
| `k8s/deployment.yaml` | Runs **3 Pods**, injects Pod metadata (Downward API), configures probes & resource limits, and manages rolling updates. | Nothing runs or self-heals in Kubernetes. |
| `k8s/service.yaml` | Stable endpoint (`port 8080`), load-balances Pods, and defines named port **`http`** (`targetPort: 5000`) used by `ServiceMonitor`. | No stable URL, and `ServiceMonitor` has no port to scrape. |

### Real-World Helm Monitoring Integration (`helm/` & `k8s/monitoring/`, Part 2)

| File | Why It Is Important | What Breaks Without It |
| :--- | :--- | :--- |
| `helm/kube-prometheus-stack-values.yaml` | Minimal overrides for fresh Helm installs (2d retention, 15s scrape, Grafana password, sidecar label). Kept in `helm/` so `kubectl apply -f k8s/monitoring/` skips it cleanly. | Fresh install falls back to chart defaults (e.g., `prom-operator` password). |
| `k8s/monitoring/servicemonitor.yaml` | Prometheus Operator CRD telling Prometheus *what* to scrape (`release: monitoring`, `app: flask-k8s-demo`, port `http`, `/metrics`). | Prometheus runs, **but never scrapes your Flask app**. |
| `k8s/monitoring/prometheusrule.yaml` | Declarative alert rules (`FlaskDemoPodDown`, `FlaskDemoHighRestarts`) loaded into Prometheus & Alertmanager. | You get graphs, **but no alerts**. |
| `k8s/monitoring/grafana-dashboard-configmap.yaml` | Dashboard-as-code (`grafana_dashboard: "1"`). Grafana's sidecar auto-imports it with zero manual clicking. | You would have to rebuild/import dashboards manually every time. |

> **Real-World Tip (How Teams Build Dashboard JSON):** Nobody writes 250 lines of dashboard JSON by hand. Engineers build panels visually in the Grafana UI, open **Dashboard settings → JSON Model** (or **Export → Save to file**), set `"id": null` and a fixed `"uid"`, paste it into a `ConfigMap` labeled `grafana_dashboard: "1"`, and commit it to Git.

---

## Official References & Self-Learning Commands

*(Note: This Flask app and dashboard JSON are custom-written for class using the official specs below — you will not find `flask-k8s-demo` itself on GitHub.)*

### Downloads
- **Python 3.12+:** https://www.python.org/downloads/
- **Docker Desktop (includes Kubernetes & `kubectl`):** https://www.docker.com/products/docker-desktop/
- **Helm CLI (install guide & releases):** https://helm.sh/docs/intro/install/ · https://github.com/helm/helm/releases
- **VS Code & Git (optional):** https://code.visualstudio.com/ · https://git-scm.com/downloads

### Official Specs & Chart Docs
- **`kube-prometheus-stack` Helm Chart:** https://artifacthub.io/packages/helm/prometheus-community/kube-prometheus-stack
- **Full default `values.yaml` (GitHub):** https://github.com/prometheus-community/helm-charts/blob/main/charts/kube-prometheus-stack/values.yaml
- **Prometheus Community Helm Repo URL:** `https://prometheus-community.github.io/helm-charts`
- **Prometheus Operator (`ServiceMonitor` & `PrometheusRule`):** https://prometheus-operator.dev/
- **Python Prometheus Client (`prometheus-client`):** https://github.com/prometheus/client_python
- **Kubernetes Concepts (`Deployment`, `Service`, `ConfigMap`, `Downward API`):** https://kubernetes.io/docs/concepts/
- **Grafana Provisioning & Dashboard JSON Model:** https://grafana.com/docs/grafana/latest/

### Built-in CLI Commands (Learn Solo Without Memorizing YAML)

```powershell
# Export every default setting of kube-prometheus-stack to inspect locally
helm show values prometheus-community/kube-prometheus-stack > default-values.yaml

# Print official field-by-field docs directly from your Kubernetes cluster
kubectl explain servicemonitor.spec
kubectl explain prometheusrule.spec.groups.rules
```

---

## Part 2 Troubleshooting

- **`kubectl` says `current-context must exist` or returns `Authentication required` / Jenkins HTML:**
  Run `kubectl config get-contexts` and switch back to Docker Desktop with `kubectl config use-context docker-desktop`. Confirm **Docker Desktop → Settings → Kubernetes** is green.
- **`ServiceMonitor` doesn't appear in Prometheus → Targets:**
  Check `helm list -n monitoring`, confirm `release:` in `servicemonitor.yaml` and `prometheusrule.yaml` matches your Helm release name (`monitoring` by default), confirm `k8s/service.yaml` has label `app: flask-k8s-demo` and port name `http`, and wait 30–60s for reload.
- **Target shows `DOWN` or `404` on `/metrics`:**
  Rebuild the Docker image (`docker build -t flask-k8s-demo:v1 .`) and restart (`kubectl rollout restart deployment/flask-demo-deployment`).
- **Grafana dashboard doesn't show up:**
  Verify `kubectl get configmap flask-demo-grafana-dashboard -n monitoring --show-labels` includes `grafana_dashboard=1`, wait ~30s, and refresh the Grafana Dashboards list.
- **Grafana panels say `Datasource prometheus was not found`:**
  On customized older `kube-prometheus-stack` installs, click **⋮ → Edit** on a panel and pick your existing **Prometheus** datasource.
- **Already had a custom `flask-monitoring` namespace from an earlier test?**
  Clean it up with `kubectl delete namespace flask-monitoring` and `kubectl delete clusterrole,clusterrolebinding flask-demo-prometheus`.
