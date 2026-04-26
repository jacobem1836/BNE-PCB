"""Flask app exposing GET /leds (26-byte bitmask) and GET /health."""
import os
from flask import Flask, Response, jsonify

from . import pipeline

app = Flask(__name__)


@app.route('/leds')
def leds():
    response = Response(pipeline.get_bitmask(), mimetype='application/octet-stream')
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.route('/health')
def health():
    return jsonify(ok=True, bitmask_bytes=pipeline.BITMASK_BYTES, led_count=pipeline.LED_COUNT)


# Start the background poller exactly once at import time.
# Skip during tests via PIPELINE_NO_POLL=1.
if not os.environ.get('PIPELINE_NO_POLL'):
    pipeline.start_polling(pipeline.POLL_INTERVAL)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
