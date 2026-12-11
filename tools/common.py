import math

import RLPy


def current_time():
    return RLPy.RGlobal.GetTime()


def frame_time(frame=None):
    if frame is None:
        return current_time()
    return RLPy.RGlobal.GetFps().IndexedFrameTime(int(frame))


def current_frame():
    return RLPy.RGlobal.GetFps().GetFrameIndex(current_time())


def require_unit_interval(value, field):
    value = float(value)
    if value < 0.0 or value > 1.0:
        raise ValueError("%s must be between 0 and 1" % field)
    return value


def require_success(result, message):
    if result != RLPy.RStatus.Success:
        raise RuntimeError(message)
    return result


def rl_string(value):
    if value is None:
        return None
    to_string = getattr(value, "ToString", None)
    if callable(to_string):
        try:
            return to_string()
        except Exception:
            pass
    return str(value)


def euler_to_quaternion(degrees):
    """XYZ Euler angles in degrees -> RQuaternion.

    RMatrix3.FromEulerAngle fills the matrix in place; its return value is not
    the RMatrix3 that RQuaternion.FromRotationMatrix expects.
    """
    degrees = degrees or {}
    matrix = RLPy.RMatrix3()
    matrix.FromEulerAngle(
        RLPy.EEulerOrder_XYZ,
        math.radians(degrees.get("x", 0)),
        math.radians(degrees.get("y", 0)),
        math.radians(degrees.get("z", 0)),
    )
    quaternion = RLPy.RQuaternion()
    quaternion.FromRotationMatrix(matrix)
    return quaternion
