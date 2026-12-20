import yaml

from common import gold_yaml
from score import role_map_from_yaml


def gold_map(table):
    return role_map_from_yaml(yaml.safe_load(gold_yaml(table)))
