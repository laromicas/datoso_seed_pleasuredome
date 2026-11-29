"""Rules for the PleasureDome seed."""
from datoso_seed_pleasuredome.dats import (
    DemulDat,
    FruitMachinesClrMameDat,
    FruitMachinesXMLDat,
    HomeBrewMameDat,
    MameDat,
    PinMameDat,
)

rules = [
    {
        'name': 'PleasureDome PinMAME DATs',
        '_class': PinMameDat,
        'seed': 'pleasuredome',
        'priority': 70,
        'rules': [
            {'key': 'name', 'operator': 'starts_with', 'value': 'PinMAME'},
            {'key': 'author', 'operator': 'eq', 'value': 'Pleasuredome'},
        ],
    },
    {
        'name': 'PleasureDome Demul DATs',
        '_class': DemulDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'rules': [
            {'key': 'name', 'operator': 'starts_with', 'value': 'Demul '},
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': HomeBrewMameDat,
        'seed': 'pleasuredome',
        'priority': 70,
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'HBMAME',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': MameDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'MAME',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': FruitMachinesXMLDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'type': 'xml',
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'Fruit Machine',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': FruitMachinesXMLDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'type': 'xml',
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'FruitMachine',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': FruitMachinesXMLDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'type': 'xml',
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'SWP Machine',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': FruitMachinesClrMameDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'type': 'clrmamepro',
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'Fruit Machine',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': FruitMachinesClrMameDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'type': 'clrmamepro',
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'FruitMachine',
            },
        ],
    },
    {
        'name': 'PleasureDome DATs',
        '_class': FruitMachinesClrMameDat,
        'seed': 'pleasuredome',
        'priority': 50,
        'type': 'clrmamepro',
        'rules': [
            {
                'key': 'name',
                'operator': 'contains',
                'value': 'SWP Machine',
            },
        ],
    },
]

def get_rules() -> list:
    """Get the rules."""
    return rules
