# Kubernetes Classroom Demo (Python Flask)

A simple, beginner-friendly **Python Flask** web application designed for teaching core **Kubernetes** concepts live in class using **Docker Desktop Kubernetes**.

Open it in a browser at `http://localhost:8080` and let students *see* load balancing, Pod identity, ConfigMaps, scaling, self-healing, and rolling updates in real time.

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
├── app.py                   # Flask app with UI, /api/info, /healthz, /readyz, /crash
├── templates/
│   └── index.html           # Classroom-friendly dashboard (no external CDNs needed)
├── requirements.txt         # Flask + Gunicorn
├── Dockerfile               # Container image build instructions
├── .dockerignore            # Keeps Docker build context small and clean
├── k8s/
│   ├── configmap.yaml       # External app configuration
│   ├── deployment.yaml      # 3 replicas, Downward API, probes, resource limits
│   └── service.yaml         # Exposes app at http://localhost:8080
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

*(Tip for class: you can also apply them one by one — `configmap.yaml`, then `deployment.yaml`, then `service.yaml` — while explaining each file.)*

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
