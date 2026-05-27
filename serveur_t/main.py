import sys, traceback, os

def _crash_handler(exc_type, exc_value, exc_tb):
    log = os.path.join(os.path.dirname(sys.executable), "crash.log")
    with open(log, "w") as f:
        f.write("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = _crash_handler


def _setup_gltf_loader():
    """Enregistre le loader GLTF manuellement (nécessaire dans l'exe gelé)."""
    _log = os.path.join(os.path.dirname(sys.executable), "gltf_debug.log")

    def _write_log(msg):
        with open(_log, "a") as f:
            f.write(msg + "\n")

    try:
        from gltf import load_model as _gltf_load
        from panda3d.core import Filename, NodePath, LoaderFileTypeRegistry
        from direct.showbase import Loader as _LoaderMod

        _write_log("[OK] Module gltf importé")

        try:
            from gltf._loader import GltfLoader
            _registry = LoaderFileTypeRegistry.getGlobalPtr()

            class _GltfEP:
                name  = 'gltf'
                group = 'panda3d.loaders'
                value = 'gltf._loader:GltfLoader'
                def load(self_ep):
                    return GltfLoader

            _registry.register_deferred_type(_GltfEP())
            _LoaderMod.Loader._loadedPythonFileTypes = True
            _write_log("[OK] GltfLoader enregistré dans LoaderFileTypeRegistry")
        except Exception as e:
            _write_log(f"[WARN] Registry: {e}\n{traceback.format_exc()}")

        _orig = _LoaderMod.Loader.loadModel

        def _loadModel_gltf(self, modelPath, loaderOptions=None, noCache=None,
                            allowInstance=False, okMissing=None,
                            callback=None, extraArgs=[], priority=None):
            path_str = str(modelPath)
            if path_str.lower().endswith(('.glb', '.gltf')):
                try:
                    if isinstance(modelPath, Filename):
                        os_path = modelPath.toOsSpecific()
                    else:
                        os_path = Filename(path_str).toOsSpecific()
                    _write_log(f"[GLTF] Chargement: {os_path}")
                    node = _gltf_load(os_path)
                    _write_log(f"[OK] Chargé: {os_path}")
                    return NodePath(node)
                except Exception as e:
                    _write_log(f"[ERR] {os_path}: {e}\n{traceback.format_exc()}")
            return _orig(self, modelPath, loaderOptions, noCache, allowInstance,
                         okMissing, callback, extraArgs, priority)

        _LoaderMod.Loader.loadModel = _loadModel_gltf
        _write_log("[OK] Loader.loadModel patché")

        try:
            from direct.actor.Actor import Actor as _Actor
            _orig_actor = _Actor.loadModel

            def _actor_loadModel_gltf(self_actor, modelPath, partName="modelRoot",
                                      lodName="lodRoot", copy=True,
                                      okMissing=None, autoBindAnims=True):
                path_str = str(modelPath)
                if path_str.lower().endswith(('.glb', '.gltf')):
                    try:
                        if hasattr(modelPath, 'toOsSpecific'):
                            os_path = modelPath.toOsSpecific()
                        else:
                            os_path = Filename(path_str).toOsSpecific()
                        _write_log(f"[Actor] Chargement: {os_path}")
                        node = _gltf_load(os_path)
                        np = NodePath(node)
                        _write_log(f"[Actor node OK] {os_path}")
                        return _orig_actor(self_actor, np, partName, lodName,
                                           copy, okMissing, autoBindAnims)
                    except Exception as e:
                        _write_log(f"[Actor ERR] {path_str}: {e}\n{traceback.format_exc()}")
                return _orig_actor(self_actor, modelPath, partName, lodName,
                                   copy, okMissing, autoBindAnims)

            _Actor.loadModel = _actor_loadModel_gltf
            _write_log("[OK] Actor.loadModel patché")
        except Exception as e:
            _write_log(f"[WARN] Patch Actor: {e}\n{traceback.format_exc()}")

    except Exception as e:
        _write_log(f"[ERR] Setup GLTF loader: {e}\n{traceback.format_exc()}")

_setup_gltf_loader()

from direct.showbase.ShowBase import ShowBase
from panda3d.core import WindowProperties
from menu import MenuPrincipal
from monde import MondeJeu


class MonJeuMultijoueur(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()

        # ── Fenêtre menu carrée (adaptée à fond2.png) ─────────────────────────
        props = WindowProperties()
        props.setTitle("Z-Village")
        props.setSize(1024, 1024)
        props.setFixedSize(True)
        self.win.requestProperties(props)

        self.menu = MenuPrincipal(self, self.lancer_la_partie)

    def lancer_la_partie(self, socket_ouvert, joueur_id):
        """
        Appelée par le menu APRÈS une connexion TCP réussie.
        Reçoit le socket déjà ouvert et l'ID du joueur pour les transmettre à MondeJeu.
        """
        # ── Passer en 16:9 ────────────────────────────────────────────────────
        props = WindowProperties()
        props.setTitle(f"Z-Village — Joueur {joueur_id}")
        props.setSize(1280, 720)
        props.setFixedSize(False)
        self.win.requestProperties(props)

        # ── Lancer le monde avec le socket et l'ID déjà connus ────────────────
        self.monde = MondeJeu(self, socket_ouvert, joueur_id)


if __name__ == "__main__":
    app = MonJeuMultijoueur()
    app.run()
