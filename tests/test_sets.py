"""Pleasuredome sets: which links are downloaded, and how Demul / PinMAME / FBNeo DATs are named."""
import pytest
from datoso.configuration import config
from datoso.seeds.unknown_seed import detect_from_rules
from datoso_seed_pleasuredome import fetch
from datoso_seed_pleasuredome.dats import (
    DemulDat,
    FinalBurnNeoDat,
    FruitMachinesClrMameDat,
    FruitMachinesXMLDat,
    MameDat,
    PinMameDat,
)
from datoso_seed_pleasuredome.rules import get_rules

BASE = 'https://github.com/pleasuredome/pleasuredome/raw/gh-pages/nonmame'
FBNEO = [f'{BASE}/fbneo/FBNeo%201.0.0.2%20ROMs%20(split).zip',
         f'{BASE}/fbneo/FBNeo%201.0.0.3%20261015%20GITb9888da%20debug%20ROMs%20(split).zip',
         f'{BASE}/fbneo/FBNeo%201.0.0.3%20261015%20GITb9888da%20debug.zip']
HEADER = '<?xml version="1.0"?>\n<datafile>\n<header>\n{fields}</header>\n<game name="g">\n<rom name="r" size="1"/>\n</game>\n</datafile>\n'


@pytest.fixture
def pd_config(monkeypatch):
    if not config.has_section('PLEASUREDOME'):
        config.add_section('PLEASUREDOME')
    monkeypatch.setitem(config['PLEASUREDOME'], 'download', 'fbneo, demul')
    monkeypatch.setitem(config['PLEASUREDOME'], 'fbneo_set', 'release')


def test_sets_are_matched_by_config_name(pd_config):
    assert fetch.selected_sets() == ['fbneo', 'demul']
    chosen = [pdset.name for pdset in fetch.PDSET if pdset.value['configVar'] in fetch.selected_sets()]
    assert chosen == ['Demul', 'FinalBurnNeo']


@pytest.mark.parametrize(('fbneo_set', 'kept'), [('release', [0]), ('debug', [1])])
def test_fbneo_links(pd_config, monkeypatch, fbneo_set, kept):
    monkeypatch.setitem(config['PLEASUREDOME'], 'fbneo_set', fbneo_set)
    assert [i for i, link in enumerate(FBNEO) if fetch.fbneo_links(link)] == kept  # never the emulator zip


def test_demul_skips_dir2dat():
    links = [f'{BASE}/demul/Demul%200.7_180428%20CHDs%20(split).zip',
             f'{BASE}/demul/Demul%200.7_180428%20CHDs%20(split)%20(dir2dat).zip']
    assert [fetch.no_dir2dat(link) for link in links] == [True, False]


def write(tmp_path, name, fields):
    path = tmp_path / name
    path.write_text(HEADER.format(fields=''.join(f'<{k}>{v}</{k}>\n' for k, v in fields.items())))
    return path


def parsed(cls, path):
    dat = cls(file=str(path))
    dat.load()
    return dat.dict()


def test_demul_naming_ignores_placeholders(tmp_path):
    path = write(tmp_path, 'Demul 0.7_180428 ROMs (split).dat', {
        'name': 'Demul 0.7_180428 ROMs (split)', 'description': 'Demul 0.7_180428 ROMs (split)',
        'version': '-insert version-', 'date': '-insert date-', 'author': '-insert author-'})
    info = parsed(DemulDat, path)
    assert info['path'] == 'Arcade/Demul/Demul ROMs (split)'
    assert (info['version'], info['date']) == ('0.7_180428', '2018-04-28')


@pytest.mark.parametrize('folder', ['MAME', 'HBMAME'])
def test_mame_placeholder_header_uses_the_file_name_version(tmp_path, folder):
    path = write(tmp_path, f'{folder} 0.289.2 CHDs (merged) (dir2dat).dat', {
        'name': f'{folder} 0.289.2 CHDs (merged)', 'description': f'{folder} 0.289.2 CHDs (merged)',
        'version': '-insert version-', 'date': '-insert date-'})
    info = parsed(MameDat, path)
    assert info['name'] == f'{folder} CHDs (merged) (dir2dat)'  # stable across releases: one record
    assert (info['version'], info['date']) == ('0.289.2', None)


def test_pinmame_naming(tmp_path):
    path = write(tmp_path, 'PinMAME 3.6.0-1227 ROMs (split).xml', {
        'name': 'PinMAME ROMs (split)', 'description': 'PinMAME ROMs (split)', 'version': '3.6.0-1227',
        'author': 'Pleasuredome'})
    assert parsed(PinMameDat, path)['path'] == 'Arcade/PinMAME/PinMAME ROMs (split)'


@pytest.mark.parametrize('header_name', ['FinalBurn Neo - Arcade Games', 'arcade'])  # release, debug
def test_fbneo_lands_where_the_fbneo_seed_puts_it(tmp_path, header_name):
    path = write(tmp_path, 'arcade.dat', {'name': header_name, 'description': header_name})
    assert parsed(FinalBurnNeoDat, path)['path'] == 'Emulators/FinalBurnNeo/roms/arcade'


def test_import_rules_tell_pinmame_from_mame(tmp_path):
    rules = sorted(get_rules(), key=lambda rule: rule['priority'], reverse=True)
    pinmame = PinMameDat(file=str(write(tmp_path, 'p.xml', {
        'name': 'PinMAME ROMs (split)', 'description': 'x', 'author': 'Pleasuredome'})))
    mame = MameDat(file=str(write(tmp_path, 'm.xml', {'name': 'MAME 0.280 ROMs (split)', 'description': 'x'})))
    demul = DemulDat(file=str(write(tmp_path, 'Demul 0.7_180428 ROMs (split).dat', {
        'name': 'Demul 0.7_180428 ROMs (split)', 'description': 'x'})))
    assert detect_from_rules(pinmame, rules)[1] is PinMameDat
    assert detect_from_rules(mame, rules)[1] is MameDat
    assert detect_from_rules(demul, rules)[1] is DemulDat


def test_fruit_xml_dats_are_named_after_their_file(tmp_path):
    path = write(tmp_path, 'Fruit Machine Layouts - Amber (20141207).dat', {
        'name': 'Amber', 'description': 'Amber', 'version': '20141207', 'author': 'Pleasuredome'})
    info = parsed(FruitMachinesXMLDat, path)
    assert info['name'] == 'Fruit Machine Layouts - Amber'
    assert (info['path'], info['date']) == ('Arcade/Fruit/Fruit Machine Layouts - Amber/Layouts', '20141207')


def test_fruit_clrmamepro_names_are_unchanged(tmp_path):
    path = tmp_path / 'Fruit Machine Snapshots - Amber (20141207).dat'
    path.write_text('clrmamepro (\n\tname "Fruit Machine Snapshots - Amber"\n\tdescription "x"\n)\n\n'
                    'game (\n\tname "g"\n\trom ( name "r.jpg" size 1 crc 00000000 )\n)\n')
    assert parsed(FruitMachinesClrMameDat, path)['name'] == 'Fruit Machine Snapshots - Amber'
