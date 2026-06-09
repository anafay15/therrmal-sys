import os
import json
import math
from flask import Flask, request, jsonify
import redis

app = Flask(__name__)

# Connect to Redis. It expects the host to be named 'redis' via Docker DNS.
redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'redis'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=0,
    decode_responses=True
)

def calculate_thermal_curve(t_initial, t_env, k, time_steps):
    """Calculates cooling curve using Newton's Law of Cooling."""
    results = []
    for t in range(time_steps):
        current_temp = t_env + (t_initial - t_env) * math.exp(-k * t)
        results.append(round(current_temp, 2))
    return results

@app.route('/health', methods=['GET'])
def health_check():
    """Checks if the API and Database are alive."""
    try:
        redis_client.ping()
        return jsonify({"status": "healthy", "redis": "connected"}), 200
    except redis.ConnectionError:
        return jsonify({"status": "degraded", "redis": "disconnected"}), 503

@app.route('/simulate', methods=['POST'])
def simulate():
    """Runs the simulation or fetches from cache."""
    data = request.json
    
    t_initial = data.get('t_initial')
    t_env = data.get('t_env')
    k = data.get('k')
    time_steps = data.get('time_steps', 10)

    if None in (t_initial, t_env, k):
        return jsonify({"error": "Missing parameters"}), 400

    # Create a unique cache key based on the physics parameters
    cache_key = f"sim:{t_initial}:{t_env}:{k}:{time_steps}"
    
    # 1. Try to get from Cache
    cached_result = redis_client.get(cache_key)
    if cached_result:
        return jsonify({"source": "cache", "data": json.loads(cached_result)}), 200

    # 2. If not in cache, run the math
    curve = calculate_thermal_curve(t_initial, t_env, k, time_steps)
    
    # 3. Store in cache for 60 seconds
    redis_client.setex(cache_key, 60, json.dumps(curve))
    
    return jsonify({"source": "calculation", "data": curve}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)