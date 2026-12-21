"""Visual profiles for the original bodies. These are not gas or pressure readings."""

# The exporter, atlas and telemetry display must agree even for a new body.
# An unclassified addition has no weather until reviewed. See SOURCES.md.
PROFILES = {
    'airless': ['Delamar'],
    'trace': ['Adir'],
    'thin': ['Ita', 'Magda', 'Cellin', 'Yela', 'Lyria', 'Wala'],
    'weather': [
        'Hurston', 'Crusader', 'ArcCorp', 'microTech', 'Arial', 'Aberdeen', 'Daymar',
        'Calliope', 'Clio', 'Euterpe', 'Pyro I', 'Monox', 'Bloom', 'Pyro IV', 'Pyro V',
        'Terminus', 'Ignis', 'Vatra', 'Fairo', 'Fuego', 'Vuur', 'Nyx I', 'Nyx II', 'Nyx III'
    ]
}
PROFILE = {name: kind for kind, names in PROFILES.items() for name in names}

def has_clouds(name):
    return PROFILE.get(name) in ('weather', 'thin')
