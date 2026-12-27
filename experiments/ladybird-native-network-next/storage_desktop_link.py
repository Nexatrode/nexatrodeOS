"""Create the desktop frontend link from the encrypted-storage browser objects."""
from pathlib import Path


def desktop_storage_compile_command(template, stage, source, output):
    command = list(template)
    if command.count('-c') != 1 or command.count('-o') != 1:
        raise ValueError('desktop browser compile template needs one source and output')
    command[command.index('-c') + 1] = str(source)
    command[command.index('-o') + 1] = str(Path(stage) / output)
    if any(Path(argument).name.endswith('.command.json') for argument in command):
        raise ValueError('nested compile-command metadata is not a compiler input')
    command.insert(1, '-DLADYBIRD_DESKTOP_WINDOW')
    return command


def desktop_storage_link_command(link, stage, raster_input):
    stage = Path(stage)
    raster_input = str(raster_input)
    replacements = {
        str(stage / 'painter.o'): str(stage / 'DesktopPainter.o'),
        str(stage / 'WindowHost.o'): str(stage / 'DesktopWindowHost.o'),
        raster_input: str(stage / 'DesktopRaster.o'),
    }
    if len(set(replacements)) != len(replacements):
        raise ValueError('desktop browser link inputs must be distinct')
    for source in replacements:
        if link.count(source) != 1:
            raise ValueError(f'expected one storage browser link input: {source}')
    if link.count('-o') != 1:
        raise ValueError('expected one link output option')
    command = [replacements.get(argument, argument) for argument in link]
    command[command.index('-o') + 1] = str(stage / 'ladybird_desktop.elf')
    return command
