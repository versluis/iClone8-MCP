import RLPy


_SEARCH_TYPES = (
    RLPy.EObjectType_Prop,
    RLPy.EObjectType_Avatar,
    RLPy.EObjectType_Camera,
    RLPy.EObjectType_Particle,
    RLPy.EObjectType_Light,
    RLPy.EObjectType_SpotLight,
    RLPy.EObjectType_PointLight,
    RLPy.EObjectType_DirectionalLight,
)

if hasattr(RLPy, "EObjectType_Path"):
    _SEARCH_TYPES += (RLPy.EObjectType_Path,)


def find_by_name(name):
    # The active Preview Camera is not always returned by FindObject, even
    # though it is a valid camera with a transform control.
    current_camera = RLPy.RScene.GetCurrentCamera()
    if current_camera is not None and current_camera.GetName() == name:
        return current_camera
    for object_type in _SEARCH_TYPES:
        obj = RLPy.RScene.FindObject(object_type, name)
        if obj is not None:
            return obj
    raise ValueError("Object not found: %s" % name)


def find_all_objects():
    """Every searchable scene object, de-duplicated.

    EObjectType_Object does not act as an "all objects" filter in iClone 8.77,
    so collect each concrete type instead. Light subtypes overlap with
    EObjectType_Light, hence the de-duplication by ID.
    """
    seen, result = set(), []
    for object_type in _SEARCH_TYPES:
        for obj in RLPy.RScene.FindObjects(object_type) or []:
            object_id = obj.GetID()
            if object_id not in seen:
                seen.add(object_id)
                result.append(obj)
    return result


def type_name(obj):
    value = obj.GetType()
    for attribute in dir(RLPy):
        if attribute.startswith("EObjectType_") and getattr(RLPy, attribute) == value:
            return attribute[len("EObjectType_"):].lower()
    return str(value)
