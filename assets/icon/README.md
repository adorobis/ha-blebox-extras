Source of the brand icon: the core BleBox icon (`blebox_icon@2x.png`, from
brands.home-assistant.io/blebox) with an orange "+" badge for "extras". BleBox is a
trademark of its owner. Regenerate the PNGs in custom_components/blebox_extras/brand:

    uv run --no-project --with cairosvg python assets/icon/make.py custom_components/blebox_extras/brand
