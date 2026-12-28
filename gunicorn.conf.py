import os
bind='0.0.0.0:'+os.getenv('PORT','10000')
workers=1
threads=1
worker_class='sync'
timeout=180
graceful_timeout=30
max_requests=40
max_requests_jitter=5
accesslog=None
errorlog='-'
