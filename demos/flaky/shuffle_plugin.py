"""Small pytest plugin: run the collected tests in a random order given by DEMO_SEED."""

import os
import random


def pytest_collection_modifyitems(items):
    seed = os.environ.get('DEMO_SEED')
    if seed:
        random.Random(int(seed)).shuffle(items)
