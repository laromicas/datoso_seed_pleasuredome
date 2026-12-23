"""The 2.0 definition: golden files, and a whole run with no network."""
import json
import zipfile
from pathlib import Path

import pytest
from datoso.seed import DatInfo
from datoso.testing import check_definition, golden, name_info, run_offline

from datoso_seed_pleasuredome.seed import SEED, SETS, SITE, wanted

TESTS = Path(__file__).parent


def test_definition():
    assert check_definition(SEED) == []


def test_golden(update_golden):
    assert golden(SEED, TESTS / 'golden', update=update_golden) == []


def test_run(tmp_path):
    run = run_offline(SEED, TESTS / 'fixtures' / 'fetch', tmp_path, {('PLEASUREDOME', 'download'): ','.join(SETS)})
    assert (run.fetched.result, run.processed.exit_code) == ('ok', 0)
    assert run.placed == [
        'Arcade/Demul/Demul ROMs (split)/Demul 0.7_180428 ROMs (split).xml',
        'Arcade/Fruit/FruitMachines/Layouts/Fruit Machine Layouts - Amber (20141207).dat',
        'Arcade/Fruit/FruitMachines/Layouts/Fruit Machine Layouts - BFMulator (20110808).dat',
        'Arcade/Fruit/FruitMachines/Layouts/Fruit Machine Layouts - JPeMu (20080525).dat',
        'Arcade/HBMAME/HBMAME - Update CHDs (v0.289.4 to v0.289.6)/Update/HBMAME - Update CHDs (v0.289.4 to v0.289.6).xml',
        'Arcade/Kawaks/Kawaks 1.65 ROMs (split)/Kawaks 1.65 ROMs (split).xml',
        'Arcade/MAME/MAME - Update CHDs (v0.287 to v0.288)/Update/MAME - Update CHDs (v0.287 to v0.288).xml',
        'Arcade/PinMAME/PinMAME 3.6.0-1227 ROMs (split)/PinMAME 3.6.0-1227 ROMs (split).xml',
        'Arcade/Raine/Raine ROMs (split)/Raine 0.97.5 ROMs (split).xml',
        'Emulators/FinalBurnNeo/roms/FBNeo 1.0.0.2 ROMs (split)/FBNeo 1.0.0.2 ROMs (split).xml',
        'Pinball/Future Pinball/Future Pinball Miscellaneous/Future Pinball Miscellaneous (2026-11-13).xml',
        'Pinball/Future Pinball/Future Pinball Original Tables [Flipperless]/Future Pinball Original Tables [Flipperless] (2026-11-13).xml',
        'Pinball/Future Pinball/Future Pinball Original Tables/Future Pinball Original Tables (2026-11-13).xml',
        'Pinball/Visual Pinball/Visual Pinball Miscellaneous/Visual Pinball Miscellaneous (2026-11-13).xml',
        'Pinball/Visual Pinball/Visual Pinball PuP-Pack Add-ons and Patches/Visual Pinball PuP-Pack Add-ons and Patches (2026-11-13).xml',
        'Pinball/Visual Pinball/Visual Pinball [DX9] PinMame Tables [MODs, HACKs]/Visual Pinball [DX9] PinMame Tables [MODs, HACKs] (2026-11-13).xml',
    ]


def parts(source, file, **header):
    named = DatInfo(header.get('name'), header.get('description'), header, Path(file))
    return name_info(SEED, named, source)


def test_placeholders_and_versions():
    named, place = parts('Demul', 'Demul 0.7_180428 ROMs (split).dat', name='Demul 0.7_180428 ROMs (split)',
                         version='-insert version-', date='-insert date-')
    assert (named.version, named.date) == ('0.7_180428', '2018-04-28')
    assert place.path == 'Arcade/Demul/Demul ROMs (split)'
    named, _ = parts('MAME', 'MAME 0.289.2 CHDs (merged) (dir2dat).dat', name='MAME 0.289.2 CHDs (merged)',
                     version='-insert version-', date='-insert date-')
    assert (named.name, named.version, named.date) == ('MAME CHDs (merged) (dir2dat)', '0.289.2', None)


@pytest.mark.parametrize(('file', 'kind', 'date'), [
    ('Fruit Machine Layouts - Amber (20141207).dat', 'Layouts', '20141207'),
    ('Fruit Machine Roms (20261123).dat', 'Roms', '20261123'),
    ('FruitMachines-2009-Rollback.dat', 'Rollback/2009', None),
])
def test_fruit_machines(file, kind, date):
    named, place = parts('FruitMachines', file, name='Amber')
    assert (place.path, named.date) == (f'Arcade/Fruit/FruitMachines/{kind}', date)


def test_which_zips():
    release, debug = 'FBNeo 1.0.0.2 ROMs (split).zip', 'FBNeo 1.0.0.3 GITb debug ROMs (split).zip'
    names = (release, debug, 'FBNeo 1.0.0.3 GITb debug.zip')  # the last one is the emulator
    assert [name for name in names if wanted('fbneo', name, debug=False)] == [release]
    assert [name for name in names if wanted('fbneo', name, debug=True)] == [debug]
    assert not wanted('demul', 'Demul 0.7 CHDs (dir2dat).zip', debug=False)


@pytest.fixture
def site(tmp_path):
    """A MAME page with these zips: ``{name: content}``; ``None``: the site has no such file."""
    def site(files):
        folder = tmp_path / 'site'
        folder.mkdir(exist_ok=True)
        page = f'{SITE}/mame/'
        (folder / 'index.html').write_text(''.join(f'<a href="{name}">x</a>' for name in files) + '<a>y</a>')
        answers = [{'url': f'{page}index.html', 'status': 200, 'body': 'index.html'}]
        for number, (name, dat) in enumerate(files.items()):
            with zipfile.ZipFile(folder / f'{number}.zip', 'w') as opened:
                opened.writestr(dat or 'x.xml', XML.format(name=Path(dat or 'x').stem))
            answers.append({'url': page + name.replace(' ', '%20'), 'status': 200 if dat else 404,
                            'body': f'{number}.zip', 'headers': {'ETag': name}})
        (folder / 'responses.json').write_text(json.dumps({'responses': answers}))
        return run_offline(SEED, folder, tmp_path, {('PLEASUREDOME', 'download'): 'mame, other'})
    return site


XML = ('<?xml version="1.0"?>\n<datafile>\n<header>\n<name>{name}</name>\n</header>\n'
       '<game name="g">\n<rom name="r" size="1" crc="00000000"/>\n</game>\n</datafile>\n')


def test_software_lists_are_folder_dats_and_an_equal_page_does_nothing(site):
    files = {'MAME 0.289 Software List ROMs (merged).zip': '32x.xml', 'MAME 0.289 CHDs (merged).zip': 'MAME 0.289 CHDs.xml'}
    first = site(files)
    assert first.placed == ['Arcade/MAME/MAME CHDs/MAME 0.289 CHDs.xml',
                            'Arcade/MAME/MAME Software List ROMs (merged)/32x.xml']
    second = site(files)
    assert (second.fetched.coverage.same, second.placed) == ({'MAME'}, first.placed)


def test_a_zip_that_fails_does_not_stop_the_others(site):
    done = site({'MAME 0.289 a.zip': 'MAME 0.289 a.xml', 'MAME 0.289 b.zip': None})
    assert (done.fetched.result, done.placed) == ('partial', ['Arcade/MAME/MAME a/MAME 0.289 a.xml'])


@pytest.mark.parametrize('files', [{}, {'MAME 0.289 b.zip': None}])
def test_a_set_with_nothing_is_a_failed_fetch(site, files):
    assert site(files).fetched.result == 'failed'
