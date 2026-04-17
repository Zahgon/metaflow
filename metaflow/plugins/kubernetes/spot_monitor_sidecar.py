import os
import sys
import time
import signal
import requests
import subprocess
from multiprocessing import Process
from datetime import datetime, timezone
from metaflow.sidecar import MessageTypes


class SpotTerminationMonitorSidecar(object):
    EC2_TYPE_URL = "http://169.254.169.254/latest/meta-data/instance-life-cycle"
    METADATA_URL = "http://169.254.169.254/latest/meta-data/spot/termination-time"
    TOKEN_URL = "http://169.254.169.254/latest/api/token"
    POLL_INTERVAL = 5  # seconds

    def __init__(self):
        self.is_alive = True
        self._process = None
        self._token = None
        self._token_expiry = 0

        if self._is_aws_spot_instance():
            self._process = Process(target=self._monitor_loop)
            self._process.start()

    def process_message(self, msg):
        if msg.msg_type == MessageTypes.SHUTDOWN:
            self.is_alive = False
            if self._process:
                self._process.terminate()

    @classmethod
    def get_worker(cls):
        return cls

    def _get_imds_token(self):
        current_time = time.time()
        if current_time >= self._token_expiry - 60:  # Refresh 60s before expiry
            try:
                response = requests.put(
                    url=self.TOKEN_URL,
                    headers={"X-aws-ec2-metadata-token-ttl-seconds": "300"},
                    timeout=1,
                )
                if response.status_code == 200:
                    self._token = response.text
                    self._token_expiry = current_time + 240  # Slightly less than TTL
            except requests.exceptions.RequestException:
                pass
        return self._token

    def _make_ec2_request(self, url, timeout):
        token = self._get_imds_token()
        headers = {"X-aws-ec2-metadata-token": token} if token else {}
        response = requests.get(url=url, headers=headers, timeout=timeout)
        return response

    def _is_aws_spot_instance(self):
        try:
            response = self._make_ec2_request(url=self.EC2_TYPE_URL, timeout=1)
            return response.status_code == 200 and response.text == "spot"
        except (requests.exceptions.RequestException, requests.exceptions.Timeout):
            return False

    def _monitor_loop(self):
        pass

    def _emit_termination_metadata(self, termination_time):
        pass
