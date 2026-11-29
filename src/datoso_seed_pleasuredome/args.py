"""Argument parser for Pleasuredome seed."""
from datoso.commands.options import SeedOption
from datoso.configuration import config

SETS = ['mame', 'hbmame', 'fruitmachines', 'demul', 'fbneo', 'kawaks', 'pinball', 'pinmame', 'raine']
FBNEO_SETS = ['release', 'debug']
DEFAULTS = {'download': 'mame,hbmame,fruitmachines', 'fbneo_set': 'release'}
OPTIONS = [
    SeedOption('-do', '--download', kind=list, choices=SETS, config='download', help='Download the specified sets'),
    SeedOption('--fbneo-set', choices=FBNEO_SETS, config='fbneo_set',
               help='FBNeo DATs to download with -do fbneo: the release or the (newer) debug build'),
]


def init_config() -> None:
    """Initialize the configuration."""
    if not config.has_section('PLEASUREDOME'):
        config['PLEASUREDOME'] = dict(DEFAULTS)
    for key, value in DEFAULTS.items():
        if not config.has_option('PLEASUREDOME', key):
            config.set('PLEASUREDOME', key, value)
