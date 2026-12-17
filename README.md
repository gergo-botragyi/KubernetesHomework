# Kubernetes homework: Two-Tier Web Application

## 1. Application overview

This application is a simple two-tier web application using Kubernetes.  
It has two parts:

Nginx frontend: Serves a simple HTML page and forwards API requests to the Python backend.  
Python backend:  Provides HTTP API endpoints, performs computationally intensive operations, and returns JSON responses.  

The backend runs two copies but an HPA can add more copies (up to five) when CPU load is high, and removes them when it's low.  
The same docker image is used for the backend and the load generator just with different environment variables.  

## 2. Architecture

```
                 Browser / curl
                       |
                       |  http://<NODE-IP>:<RANDOM_PORT_2>
                       v
              +-------------------+
              | Service           |  NodePort (nginx-frontend)
              +-------------------+
                       |
                       v
              +-------------------+      ConfigMap (nginx.conf, index.html)
              | Nginx frontend    |<-----------------------------------
              | 1 pod             |
              +-------------------+
                       |
                       |  http://python-backend:<RANDOM_PORT_1>
                       v
              +-------------------+
              | Service           |  ClusterIP (python-backend)
              +-------------------+
                    ^        |
                    |        +--------------+
                    |                       |
                    |                       v
 +----------------------+     +--------------------------------+
 | Python load generator|     | Python backend                 |
 | 1 pod                |     | 2 to 5 pods                    |
 | (same image,         |     | scaled by the HPA (CPU, 50%)   |
 | APP_MODE=            |     +--------------------------------+
 | load-generator)      |
 +----------------------+
          ^
          |
  ConfigMap load-generator-config
  (BACKEND_URL, REQUEST_INTERVAL, COMPUTE_DURATION, CONCURRENT_REQUESTS)
```

## 3. Docker image creation

The `Dockerfile` in `python-app/` builds one image that is used by both the backend and the load generator.  
You can build it from inside the `python-app/` folder with this command, changing the name and version number if needed:  

```
docker build -t python-homework:1.0 .
```

## 4. Kubernetes deployment

The plain manifest files are in the `helm/webapp/templates` folder. You need to change the values read by helm to static ones.  
After this, run:  

```
kubectl create namespace 'SOMETHING'
```

Replacing 'SOMETHING' with the namespace you use in the manifest files.  

Next run:  

```
kubectl apply -f helm/webapp/templates
```

## 5. Load generation

The load generator is the same Python program as the backend, started with `APP_MODE=load-generator`. It runs forever. In each round it sends several `/api/compute` requests at the same time to the `python-backend` Service, writes the results (or errors) to its log, waits a little, and starts the next round.  

Parameters:  
- REQUEST_INTERVAL: Seconds to wait between rounds  
- COMPUTE_DURATION: How many seconds each calculation runs  
- CONCURRENT_REQUESTS: How many requests are sent at the same time in a round  

## 6. Resource management

Every container has a request and a limit for CPU and memory:
 
Python backend: CPU request: 100m, CPU limit: 500m, Memory request: 128Mi, Memory limit: 256Mi  
Nginx frontend: CPU request: 50m, CPU limit: 250m, Memory request: 64Mi, Memory limit: 128Mi  
Load generator: CPU request: 50m, CPU limit: 200m, Memory request: 64Mi, Memory limit: 128Mi  
 
Where 100m means 100 millicores, which is 0.1 of one CPU core and 128Mi means 128 mebibyte (1024 x 1024 bytes).

What is the difference between CPU requests and CPU limits?  
A request is the amount of CPU that Kubernetes reserves for the container. It is used to choose a node for the pod. A limit is the maximum amount the container is allowed to use.  
 
What happens when a container tries to use more CPU than its limit?  
It is throttled, which means it is slowed down. It keeps running and is not killed.  
 
What happens when a container goes over its memory limit?  
It is killed and Kubernetes restarts it.  
 
Why are CPU requests important for HPA?  
The HPA calculates CPU utilization as the actual usage divided by the CPU request. For example, 100m usage with a 100m request is 100%. Without a request there is no percentage to compare with the 50% target.  
 
Which component uses the most CPU during the high-load experiment?  
The Python backend. It does the prime-number calculations. The load generator only sends requests and waits for the answers, and Nginx only forwards a few requests.  

## 7. HPA

The HPA watches the python deployment. It measures the average CPU use of all backend pods, compared with their CPU request (100m).  
If the average is above the set limit it adds pods. If it is below the limit for a while it removes pods.  
The number of pods always stays between the minimum and maximum set number of pods.  

## 8. Fault tolerance

Results of deleting and recreating Pods are demonstrated by screenshots. (In a nutshell: A Pod with a different name was created)  

What is the role of a Deployment?  
It describes how many copies of an application should run and with which image. It creates and manages the ReplicaSet and does rolling updates when the image or settings change.  
 
What is the role of a ReplicaSet?  
It makes sure that the requested number of identical pods is always running. If a pod disappears it creates a new one.  
 
What is the role of a Service?  
It gives a group of pods one stable name and address, and spreads the traffic over the pods that are ready. Pods can come and go, but the Service address stays the same.  
 
Why does deleting a Pod not permanently break the application?  
The ReplicaSet sees that there are fewer pods than wanted and creates a new one. While that happens, the Service sends the traffic to the pods that are still running. The backend has at least 2 pods, so it stays available.  
 
What happens to the HPA replica count when a Python Pod is deleted?  
Nothing changes. The HPA's wanted number of replicas stays the same, so the ReplicaSet just creates the missing pod again.  

## 9. Helm

The chart is in `helm/webapp/`.  
The chart creates: the backend python deployment, service and HPA, the frontend nginx deployment, NodePort service and ConfigMap, and the load generator deployment and ConfigMap. It does not create the namespace. The namespace is created by Helm's `--create-namespace` option and comes from the `--namespace` flag.  

Install or upgrade:  

```
./deploy.sh
```

Uninstall:  
 
```
helm uninstall webapp -n webapp
```

## 10. Test results

All test results and demonstations are screenshotted as specified.