from setuptools import setup

setup(
    name="MonJeu",
    options={
        'build_apps': {
            'include_patterns': [
                '**/*.glb',    
                '**/*.png',     
                '**/*.wav',     
                '**/*.ogg',
                '**/*.mp3',
                '*.txt',
                'Site web/**/*',
            ],
            
            'exclude_patterns': [
                'serveur_t/*.py', 
                '**/*.bat',      
                '.gitignore',
            ],

            'console_apps': {
                'MonJeu_Client': 'serveur_t/main.py',
                'MonJeu_Serveur': 'serveur_t/serveur.py',
            },
            
            'include_modules': {
                'MonJeu_Client': [
                    'gltf', 'gltf._loader', 'gltf._converter',
                    'gltf._converter_maps', 'gltf.parseutils', 'gltf.version',
                ],
            },

            'plugins': [
                'pandagl',
                'p3openal_audio',
            ],
            
            'platforms': [
                'win_amd64', 
            ],
            
            'log_filename': '$USER_APPDATA/MonJeu/output.log',
            'log_append': False,
        }
    }
)