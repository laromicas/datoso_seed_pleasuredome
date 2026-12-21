"""PleasureDome Dat class to parse different types of dat files."""
import json
import logging
import re
from pathlib import Path

from datoso.configuration import config
from datoso.repositories.dat_file import ClrMameProDatFile, DatFile, DirMultiDatFile, XMLDatFile

logger = logging.getLogger(__name__)

# pylint: disable=attribute-defined-outside-init,unsupported-membership-test


def mame_dat_factory(file: str) -> DatFile | None:
    """Dat factory."""
    ext = Path(file).suffix
    if ext in ('.dat', '.xml'):
        return MameDat
    if Path.is_dir(file):
        return MameDirDat
    return None

def hbmame_dat_factory(file: str) -> DatFile | None:
    """Dat factory."""
    ext = Path(file).suffix
    if ext in ('.dat', '.xml'):
        return HomeBrewMameDat
    if Path.is_dir(file):
        return HomeBrewMameDirDat
    return None


def get_version(string: str) -> str | None:
    """Get the version from the dat file."""
    search = re.findall(r'0\.[0-9]*[\.[0-9]*]?', str(string))
    if search:
        return search[-1]
    return None


PLACEHOLDER = re.compile(r'^-insert .*-$')


def drop_placeholders(header: dict) -> None:
    """Remove '-insert …-' template values (some dir2dat and Demul headers), so file-name fallbacks apply."""
    for key, value in list(header.items()):
        if isinstance(value, str) and PLACEHOLDER.match(value):
            del header[key]


def remove_extra_spaces(string: str) -> str:
    """Remove extra spaces from the dat file."""
    return re.sub(' +', ' ', string)


class MameDirDat(DirMultiDatFile):
    """Mame Dir Dat class."""

    seed: str = 'pleasuredome'

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        self.company = None
        self.system = 'MAME'
        self.suffix = None
        self.prefix = self.system_type = 'Arcade'
        file_name = str(self.file)
        self.version = get_version(file_name)

        if 'Update' in file_name:
            self.suffix = 'Update'
        else:
            self.name = remove_extra_spaces(self.name.replace(self.version, ''))

        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]


class MameDat(XMLDatFile):
    """Mame Dat class."""

    seed: str = 'pleasuredome'

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        drop_placeholders(self.header)
        if PLACEHOLDER.match(str(self.date or '')):
            self.date = None
        self.company = 'MAME'
        self.suffix = None
        self.prefix = self.system_type = 'Arcade'
        file_name = str(self.file)
        self.version = self.header.get('version', get_version(file_name))

        if 'Update' in file_name:
            self.suffix = 'Update'
        else:
            try:
                self.name = remove_extra_spaces(self.name.replace(self.version, ''))
            except TypeError:
                logger.debug('Cannot strip the version: name %r, version %r, header %r', self.name, self.version,
                             self.__dict__['header'])
                raise
        if 'dir2dat' in file_name and 'dir2dat' not in self.name:
            self.name = f'{self.name} (dir2dat)'
        self.system = self.name

        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]


class HomeBrewMameDirDat(MameDirDat):
    """HomeBrew Mame Dir Dat class."""

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        super().initial_parse()
        self.company = ''
        self.system = 'HBMAME'


class HomeBrewMameDat(MameDat):
    """HomeBrew Mame Dat class."""

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        super().initial_parse()
        self.company = 'HBMAME'



class RaineDat(MameDat):
    """HomeBrew Mame Dat class."""

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        super().initial_parse()
        self.company = 'Raine'

class PinballDat(XMLDatFile):
    """HomeBrew Mame Dat class."""

    allowed_systems = ['Future Pinball', 'Visual Pinball']

    def get_system(self) -> str:
        """Get the system from the dat file."""
        for system in self.allowed_systems:
            if system in self.name:
                return system
        return 'Pinball'

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        # Remove date from name
        self.name = self.name.split('(')[0].strip()
        self.company = None
        self.system = self.get_system()
        self.suffix = self.name

        self.overrides()

        if self.modifier or self.system_type:
            self.prefix = config.get('PREFIXES', self.modifier or self.system_type, fallback='Pinball')
        else:
            self.prefix = None

        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]

class KawaksDat(MameDat):
    """HomeBrew Mame Dat class."""

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        super().initial_parse()
        self.company = 'Kawaks'


DEMUL_VERSION = re.compile(r'(\d+\.\d+)_(\d{2})(\d{2})(\d{2})')


class DemulDat(MameDat):
    """Demul Dat class; its header fields are '-insert …-' placeholders, the version and date are in the file name."""

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        drop_placeholders(self.header)
        if match := DEMUL_VERSION.search(Path(self.file).stem):
            version, year, month, day = match.groups()
            self.header['version'] = f'{version}_{year}{month}{day}'
            self.date = f'20{year}-{month}-{day}'
        else:
            self.date = None
        super().initial_parse()
        self.company = 'Demul'
        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]


class PinMameDat(MameDat):
    """PinMAME Dat class."""

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        super().initial_parse()
        self.company = 'PinMAME'
        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]


class FinalBurnNeoDat(XMLDatFile):
    """FinalBurn Neo Dat class: same destination as the fbneo seed (Emulators/FinalBurnNeo/roms/<system>)."""

    seed: str = 'pleasuredome'

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file; the file name is FBNeo's short system name (arcade.dat, coleco.dat, …)."""
        self.prefix = 'Emulators'
        self.company = 'FinalBurnNeo/roms'
        self.system = Path(self.file).stem
        self.suffix = ''
        self.date = ''
        return [self.prefix, self.company, self.system, self.suffix, self.date]


def fruit_machine_factory(file_name: str) -> DatFile | None:
    """Fruit Dat factory."""
    dat_class = DatFile.class_from_file(file_name)
    if dat_class == XMLDatFile:
        return FruitMachinesXMLDat
    if dat_class == ClrMameProDatFile:
        return FruitMachinesClrMameDat
    logger.error('Unknown Fruit Machine Dat file: %s', file_name)
    return None


FRUIT_DATE = re.compile(r'\s*\(\d{8}\)$')


def fruit_name(file: str | Path) -> str:
    """Name of a Fruit Machines DAT: its file name without the date (XML headers only say `Amber`, `MFME`, …)."""
    return FRUIT_DATE.sub('', Path(file).stem)


class FruitMachinesXMLDat(XMLDatFile):
    """Fruit Machines Dat class."""

    def load(self, *, load_games: bool = False) -> None:
        """Load the dat file, named after its file."""
        super().load(load_games=load_games)
        self.name = fruit_name(self.file)

    def load_metadata_file(self) -> dict:
        """Load the metadata file."""
        file  = Path(self.file)
        metadata_file = file.parent / 'metadata.txt'
        metadata = {}
        if metadata_file.exists():
            with open(metadata_file, encoding='utf-8') as file:
                metadata = json.load(file)
        return metadata

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        name = self.name
        extra_data = self.load_metadata_file()

        name = name.split('(')[0].strip()
        self.suffix = get_suffix(self.file)

        self.company = 'Fruit'
        self.system = extra_data.get('folder', name)

        self.prefix = 'Arcade'

        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]

    def get_date(self) -> str:
        """Get the date from the dat file."""
        if self.file and '(' in str(self.file):
            file = str(self.file)
            self.date = file[file.find('(')+1:file.find(')')]
        return self.date


class FruitMachinesClrMameDat(ClrMameProDatFile):
    """Fruit Machines Dat class."""

    seed: str = 'pleasuredome'

    def load(self, *, load_games: bool = False) -> None:
        """Load the dat file, named after its file."""
        super().load(load_games=load_games)
        self.name = fruit_name(self.file)

    def load_metadata_file(self) -> dict:
        """Load the metadata file."""
        file = Path(self.file)
        file_name = file.parent / 'metadata.txt'
        metadata = {}
        if Path.exists(file_name):
            with open(file_name, encoding='utf-8') as file:
                metadata = json.load(file)
        return metadata

    def initial_parse(self) -> list:
        # pylint: disable=R0801
        """Parse the dat file."""
        name = self.name
        extra_data = self.load_metadata_file()
        # print(extra_data)
        # exit()

        name = name.split('(')[0].strip()
        self.suffix = get_suffix(self.file)

        self.company = 'Fruit'
        self.system = extra_data.get('folder', name)

        self.prefix = 'Arcade'
        return [self.prefix, self.company, self.system, self.suffix, self.get_date()]

    def get_date(self) -> str:
        """Get the date from the dat file."""
        if self.file and '(' in str(self.file):
            file = str(self.file)
            self.date = file[file.find('(')+1:file.find(')')]
        return self.date

def get_suffix(file_name: str) -> str:
    """Get the suffix from the dat file."""
    if 'Layouts' in str(file_name):
        return 'Layouts'
    elif 'MPU5 Hexfiles' in str(file_name):
        return 'MPU5 Hexfiles'
    elif 'Snapshots' in str(file_name):
        return 'Snapshots'
    elif 'Rollback' in str(file_name):
        if '2009' in str(file_name):
            return 'Rollback/2009'
        if '2018' in str(file_name):
            return 'Rollback/2018'
        return 'Rollback'
    elif 'SWP Machine Roms' in str(file_name):
        return 'SWP Machine Roms'
    return 'Roms'
