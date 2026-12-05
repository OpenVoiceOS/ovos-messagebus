# Copyright 2019 Mycroft AI Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""Message bus configuration loader."""
from collections import namedtuple

from ovos_config.config import Configuration
from ovos_utils.log import LOG

MessageBusConfig = namedtuple(
    'MessageBusConfig',
    ['host', 'port', 'route', 'ssl']
)


def load_message_bus_config(**overrides):
    """Read host, port, route and ssl from the `websocket` config block.

    A truthy `host`, `port` or `route` override wins over the config value.
    An `ssl` override wins whenever the key is present.
    """
    LOG.info('Loading message bus configs')
    config = Configuration()

    try:
        websocket_configs = config['websocket']
    except KeyError as ke:
        LOG.error('No websocket configs found ({})'.format(repr(ke)))
        raise
    mb_config = MessageBusConfig(
        host=overrides.get('host') or websocket_configs.get('host'),
        port=overrides.get('port') or websocket_configs.get('port'),
        route=overrides.get('route') or websocket_configs.get('route'),
        ssl=overrides['ssl'] if 'ssl' in overrides else websocket_configs.get('ssl')
    )
    if not all([mb_config.host, mb_config.port, mb_config.route]):
        error_msg = 'Missing one or more websocket configs'
        LOG.error(error_msg)
        raise ValueError(error_msg)

    return mb_config
