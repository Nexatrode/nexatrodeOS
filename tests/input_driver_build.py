"""Build the public VirtIO input driver without mutating cached SDK inputs."""
import shutil


def build(root, out, inputs, run):
    stage = out / 'input-build'
    stage.mkdir(exist_ok=True)
    # The network build has already built this public SDDF support library.
    shutil.copyfile(out / 'network/libsddf_util_debug.a',
                    stage / 'libsddf_util_debug.a')
    # Force rebuilding even when resuming a stage with stale dependency files.
    (stage / 'input_driver.o').unlink(missing_ok=True)
    run('make', '-C', root / 'tests/input',
        f'BUILD_DIR={stage}', f'MICROKIT_SDK={inputs}/sdk',
        'MICROKIT_BOARD=qemu_virt_aarch64_el1', 'MICROKIT_CONFIG=smp-debug',
        f'SDDF={inputs.parent}/sddf-personal-os')
    shutil.copyfile(stage / 'input_driver.elf', out / 'input_driver.elf')
