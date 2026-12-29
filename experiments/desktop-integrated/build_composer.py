"""Build a private Microkit composer with bounded runtime-manager resources."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REVISION = "ec86afdcd662b5976d11d4994acf1b11a2979882"


def desktop_service_names(*, ladybird=False, ladybird_workers=False, desktop_maps=False, files_picker=False):
    import importlib.util
    runtime_path = Path(__file__).resolve().parent.parent / "desktop-apps/runtime_manifest.py"
    runtime_spec = importlib.util.spec_from_file_location("desktop_inventory", runtime_path)
    runtime = importlib.util.module_from_spec(runtime_spec)
    runtime_spec.loader.exec_module(runtime)
    apps = dict(runtime.APPS)
    if ladybird:
        apps.pop("netsurf")
        services=(*runtime.LADYBIRD["services"], *(runtime.WORKER_DOMAINS if ladybird_workers else ()))
        apps["ladybird"] = {**runtime.LADYBIRD,"services":services}
    names = [name for app in apps.values() for name in (app["frontend"], *app["services"])]
    if desktop_maps:
        names.extend(("offline_map", "map_store"))
    if files_picker:
        names.append("files_picker")
    return names


def mobile_service_names(*, files_picker=False, browser_storage=False, ladybird=False, ladybird_workers=False):
    names=["offline_map", "map_store"]
    if files_picker:
        names.append("files_picker")
    # These SimpleX processes retain chat, receive, or media state in writable
    # pages. Include them in the phone's fixed OS-lock session catalog.
    names.extend(("messages_app", "simplex_agent", "photo_reader", "photo_worker", "transcript_worker"))
    if browser_storage:
        ladybird = True
    if ladybird:
        names.extend(("native_browser", "browser_https", "image_decoder"))
    if ladybird_workers:
        if not ladybird:
            raise ValueError("mobile Worker supervision requires Ladybird")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ladybird-native-sites'))
        from worker_slots import WORKER_DOMAINS
        names.extend(WORKER_DOMAINS)
    return names


def replace(path, before, after):
    text = path.read_text()
    if text.count(before) != 1:
        raise RuntimeError(f"unexpected pinned source in {path}")
    path.write_text(text.replace(before, after))


def reserve_arm64_initialiser_copy_slot(checkout):
    initialiser = checkout / "tool/microkit/src/capdl/initialiser.rs"
    replace(initialiser, "        let phdrs_table_vaddr = self.elf.next_vaddr(INITIALISER_GRANULE_SIZE);\n", "")
    anchor = "        let expected_phdrs_table_size_bytes = size_of::<ElfProgramHeader64>() * expected_phnum;\n"
    replace(initialiser, anchor, anchor + '''
        let small_page = INITIALISER_GRANULE_SIZE as u64;
        let large_page = PageSize::Large as u64;
        let mut phdrs_table_vaddr = self.elf.next_vaddr(INITIALISER_GRANULE_SIZE);
        let image_end = round_up(phdrs_table_vaddr + expected_phdrs_table_size_bytes as u64, small_page);
        // The QEMU ARM64 kernel maps an IPC page and a bootinfo page after
        // the initial task. If only the bootinfo page crosses a large-page
        // boundary, it installs a small-page table in the slot CapDL uses
        // to fill large frames. Move the real header table to the next block
        // so both kernel pages precede CapDL's temporary large-page mapping.
        if (image_end + small_page) % large_page == 0 {
            phdrs_table_vaddr = image_end + small_page;
        }
''')


def build(source, output, pool_bits=24, simplex_session=False, desktop_session=False, desktop_maps=False, mobile_maps_session=False, files_picker=False, desktop_ladybird=False, mobile_browser_storage=False, mobile_ladybird=False, desktop_ladybird_workers=False, mobile_ladybird_workers=False):
    if desktop_ladybird and not desktop_session:
        raise ValueError("--desktop-ladybird requires --desktop-session")
    if desktop_ladybird_workers and not (desktop_ladybird and desktop_session):
        raise ValueError("--desktop-ladybird-workers requires --desktop-session --desktop-ladybird")
    if mobile_browser_storage and not mobile_maps_session:
        raise ValueError("--mobile-browser-storage requires --mobile-maps-session")
    if mobile_browser_storage:
        mobile_ladybird = True
    if mobile_ladybird and not mobile_maps_session:
        raise ValueError("--mobile-ladybird requires --mobile-maps-session")
    if mobile_ladybird_workers and not (mobile_ladybird and mobile_maps_session):
        raise ValueError("--mobile-ladybird-workers requires mobile Ladybird supervision")
    if output.is_relative_to(source.resolve()):
        raise ValueError("composer output must be outside the shared source checkout")
    output.mkdir(parents=True, exist_ok=True)
    checkout = output / "source"
    if checkout.exists():
        raise ValueError("use a fresh composer output directory")
    subprocess.run(["git", "init", "--quiet", str(checkout)], check=True)
    subprocess.run(["git", "-C", str(checkout), "fetch", "--quiet", "--depth=1",
                    str(source.resolve()), REVISION], check=True)
    subprocess.run(["git", "-C", str(checkout), "checkout", "--quiet", "--detach", "FETCH_HEAD"], check=True)
    if mobile_maps_session:
        reserve_arm64_initialiser_copy_slot(checkout)
    cspace = checkout / "tool/microkit/src/sdf/cspace.rs"
    replace(cspace, "    VSpace,\n}", "    VSpace,\n    RuntimePool,\n    RuntimeCNode,\n    RuntimeAsid,\n}")
    anchor = '                "cap_vspace" => CapMap::from_xml(CapMapType::VSpace, xml_sdf, &*child)?,'
    replace(cspace, anchor, anchor + """
                "cap_runtime_pool" => CapMap::from_xml(CapMapType::RuntimePool, xml_sdf, &*child)?,
                "cap_runtime_cnode" => CapMap::from_xml(CapMapType::RuntimeCNode, xml_sdf, &*child)?,
                "cap_runtime_asid" => CapMap::from_xml(CapMapType::RuntimeAsid, xml_sdf, &*child)?,""")
    builder = checkout / "tool/microkit/src/capdl/builder.rs"
    anchor = "                CapMapType::VSpace => capdl_util_make_page_table_cap(pd_src_shadow_cspace.vspace),"
    replace(builder, anchor, anchor + """
                CapMapType::RuntimePool => {
                    if cap_map.pd != pd.name { return Err("runtime resources must be local".into()); }
                    let id = spec_container.add_root_object(NamedObject {
                        name: Some(format!("{}_runtime_pool", pd.name)),
                        object: Object::Untyped(object::Untyped { size_bits: 24, paddr: None }),
                    });
                    Cap::Untyped(sel4_capdl_initializer_types::cap::Untyped { object: id })
                },
                CapMapType::RuntimeCNode => {
                    if cap_map.pd != pd.name { return Err("runtime resources must be local".into()); }
                    let mut initial = Vec::new();
                    if let Some(endpoint) = pd_src_shadow_cspace.endpoint {
                        initial.push(capdl_util_make_cte(0,
                            capdl_util_make_endpoint_cap(endpoint, RIGHTS_FAULT_HANDLER_EP, 0)));
                    }
                    let id = capdl_util_make_cnode_obj(&mut spec_container,
                        &format!("{}_runtime", pd.name), 12, initial);
                    // Full-depth alias for CNode invocations, alongside the
                    // root branch used to address newly allocated capabilities.
                    pd_shadow_cspaces[&pd.name].insert_cap_into_microkit_cnode(
                        &mut spec_container, 458, capdl_util_make_cnode_cap(id, 0, 0));
                    capdl_util_make_cnode_cap(id, 0, 46)
                },
                CapMapType::RuntimeAsid => {
                    if cap_map.pd != pd.name { return Err("runtime resources must be local".into()); }
                    let id = spec_container.add_root_object(NamedObject {
                        name: Some(format!("{}_runtime_asid", pd.name)),
                        object: Object::AsidPool(object::AsidPool { high: Word(1) }),
                    });
                    spec_container.spec.asid_slots.push(id);
                    Cap::AsidPool(sel4_capdl_initializer_types::cap::AsidPool { object: id })
                },""")
    replace(builder, "    // Only for aesthetic purposes:",
            """    for pool in spec_container.spec.asid_slots.iter_mut() {
        *pool = obj_old_id_to_new_id[pool];
    }

    // Only for aesthetic purposes:""")
    if pool_bits != 24:
        replace(builder, "size_bits: 24, paddr: None", f"size_bits: {pool_bits}, paddr: None")
    sizes = checkout / "tool/microkit/src/capdl/spec.rs"
    replace(sizes, "        Object::Endpoint => ObjectType::Endpoint.fixed_size_bits(sel4_config).unwrap(),",
            "        Object::Untyped(ut) => ut.size_bits as u64,\n"
            "        Object::Endpoint => ObjectType::Endpoint.fixed_size_bits(sel4_config).unwrap(),")
    managed_names=[]
    if simplex_session or desktop_session or mobile_maps_session:
        import importlib.util
        spec = importlib.util.spec_from_file_location("session_composer", Path(__file__).parent.parent / "desktop-simplex/composer_patch.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if mobile_maps_session:
            managed_names=mobile_service_names(files_picker=files_picker,browser_storage=mobile_browser_storage,
                                               ladybird=mobile_ladybird,ladybird_workers=mobile_ladybird_workers)
            module.patch(builder,replace,service_names=tuple(managed_names),parent_name="maps_lock_manager")
        elif desktop_session:
            names=tuple(desktop_service_names(ladybird=desktop_ladybird,
                                              ladybird_workers=desktop_ladybird_workers,
                                              desktop_maps=desktop_maps,
                                              files_picker=files_picker))
            managed_names=list(names)
            module.patch(builder,replace,service_names=names,parent_name='desktop_manager')
        else:
            managed_names=list(module.NAMES)
            module.patch(builder, replace)
    subprocess.run(["cargo", "+nightly-2026-09-25", "build", "--locked", "--release",
                    "--manifest-path", str(checkout / "Cargo.toml"), "-p", "microkit-tool",
                    "--target-dir", str(output / "target")], check=True)
    patch = subprocess.check_output(["git", "-C", str(checkout), "diff", "--binary"])
    (output / "composer.patch").write_bytes(patch)
    (output / "provenance.json").write_text(json.dumps({
        "microkit_revision": REVISION,
        "arm64_initialiser_copy_slot": mobile_maps_session,
        "runtime_pool_bits": pool_bits,
        "simplex_session": simplex_session,
        "desktop_session": desktop_session,
        "desktop_maps": desktop_maps,
        "desktop_ladybird": desktop_ladybird,
        "desktop_ladybird_workers": desktop_ladybird_workers,
        "mobile_maps_session": mobile_maps_session,
        "mobile_browser_storage": mobile_browser_storage,
        "mobile_ladybird": mobile_ladybird,
        "mobile_ladybird_workers": mobile_ladybird_workers,
        "files_picker": files_picker,
        "service_names": managed_names,
        "patch_sha256": hashlib.sha256(patch).hexdigest(),
        "composer_sha256": hashlib.sha256((output / "target/release/microkit").read_bytes()).hexdigest(),
        "scope": "private disposable experiment; bounded resources for the trusted manager",
    }, indent=2) + "\n")
    return output / "target/release/microkit"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--pool-bits", type=int, choices=(24, 26), default=24)
    parser.add_argument("--simplex-session", action="store_true", help="enable the disposable, parent-managed SimpleX service group")
    parser.add_argument("--desktop-session", action="store_true", help="enable the disposable parent-managed three-app desktop group")
    parser.add_argument('--desktop-maps',action='store_true',help='include Maps renderer and disk service in the managed desktop group')
    parser.add_argument('--desktop-ladybird',action='store_true',help='replace the NetSurf frontend with Ladybird in the managed desktop catalog')
    parser.add_argument('--desktop-ladybird-workers',action='store_true',help='include the isolated dedicated-worker service in the managed desktop catalog')
    parser.add_argument("--mobile-maps-session",action="store_true")
    parser.add_argument("--mobile-browser-storage",action="store_true",help="include Ladybird, HTTPS and image decoding in the mobile OS-lock session group")
    parser.add_argument("--mobile-ladybird",action="store_true",help="include Ladybird, HTTPS and its isolated image decoder in the mobile OS-lock session group")
    parser.add_argument("--mobile-ladybird-workers",action="store_true",help="add the dedicated-worker service to mobile OS-lock supervision")
    parser.add_argument("--files-picker",action="store_true")
    arguments = parser.parse_args()
    if sum((arguments.simplex_session,arguments.desktop_session,arguments.mobile_maps_session))>1:parser.error("choose one managed service catalog")
    if arguments.simplex_session and arguments.desktop_session:parser.error('choose one managed service catalog')
    if arguments.desktop_maps and not arguments.desktop_session:parser.error('--desktop-maps requires --desktop-session')
    print(build(arguments.source, arguments.output.resolve(), arguments.pool_bits, arguments.simplex_session,arguments.desktop_session,arguments.desktop_maps,arguments.mobile_maps_session,arguments.files_picker,arguments.desktop_ladybird,arguments.mobile_browser_storage,arguments.mobile_ladybird,arguments.desktop_ladybird_workers,arguments.mobile_ladybird_workers))
