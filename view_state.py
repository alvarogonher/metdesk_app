"""Namespace independently rendered generation controls without global mutation."""
from collections.abc import MutableMapping

class NamespacedState(MutableMapping):
    def __init__(self,state,prefix):self.state=state;self.prefix=prefix
    def __getitem__(self,key):return self.state[self.prefix+key]
    def __setitem__(self,key,value):self.state[self.prefix+key]=value
    def __delitem__(self,key):del self.state[self.prefix+key]
    def __iter__(self):return (key[len(self.prefix):] for key in self.state if key.startswith(self.prefix))
    def __len__(self):return sum(1 for _ in self)
