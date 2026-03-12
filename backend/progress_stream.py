import time
import queue
import json
from flask import Blueprint, Response, stream_with_context

progress_stream_bp = Blueprint('progress_stream', __name__)

# Global queue for demo (replace with per-session/ID for production)
progress_queue = queue.Queue()

def push_progress(message):
    progress_queue.put({'message': message})

@progress_stream_bp.route('/api/progress-stream')
def progress_stream():
    def event_stream():
        while True:
            try:
                update = progress_queue.get(timeout=60)
                msg = update['message']
                # Send a proper JSON payload for EventSource clients
                payload = json.dumps({
                    'message': msg
                })
                yield f"data: {payload}\n\n"
            except queue.Empty:
                break
    return Response(stream_with_context(event_stream()), mimetype='text/event-stream')
