import time

model_metrics = {}

def record_response_time(provider, elapsed):
    model_metrics[provider] = elapsed

def measure_response_time(start_time):
    """Calculate how long a model takes to respond."""

    end_time = time.time()

    response_time = end_time - start_time

    return response_time

if __name__ == "__main__":
    start = time.time()

    time.sleep(2)

    elapsed = measure_response_time(start)

    print(f"Response time: {elapsed:.2f} seconds")