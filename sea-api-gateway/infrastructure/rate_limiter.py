"""API Gateway — Rate limiter par service"""
import time
from collections import defaultdict,deque
class RateLimiter:
    def __init__(self,rpm:int=1000):
        self.rpm=rpm;self._windows:dict[str,deque]=defaultdict(lambda:deque())
    def is_allowed(self,key:str)->bool:
        now=time.time();window=self._windows[key]
        while window and now-window[0]>60:window.popleft()
        if len(window)>=self.rpm:return False
        window.append(now);return True
