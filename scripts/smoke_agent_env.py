from __future__ import annotations

import importlib.metadata
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_VERSIONS = {
    "casadi": "3.8.0",
    "control": "0.10.2",
    "matplotlib": "3.11.1",
    "mujoco": "3.3.7",
    "numpy": "2.4.3",
    "osqp": "1.1.3",
    "pillow": "12.2.0",
    "scipy": "1.17.1",
    "shapely": "2.1.2",
    "sympy": "1.14.0",
}


def main(agent_env: Path, base_python: Path) -> None:
    agent_env = agent_env.resolve(strict=True)
    resolved_py = shutil.which(str(base_python)) or str(base_python.resolve(strict=True))
    expected_base = Path(
        subprocess.check_output(
            [resolved_py, "-c", "import sys; print(sys.base_prefix)"],
            text=True,
        ).strip()
    ).resolve()
    if Path(sys.prefix).resolve() != agent_env:
        raise RuntimeError(f"unexpected Agent Python prefix: {sys.prefix}")
    if Path(sys.base_prefix).resolve() != expected_base:
        raise RuntimeError(f"unexpected Agent Python base prefix: {sys.base_prefix}")
    for distribution, expected in EXPECTED_VERSIONS.items():
        actual = importlib.metadata.version(distribution)
        if actual != expected:
            raise RuntimeError(f"unexpected {distribution} version: {actual}, expected {expected}")
    if importlib.util.find_spec("bpy") is not None:
        raise RuntimeError("Agent Python must not import bpy")

    with tempfile.TemporaryDirectory(prefix="agent-env-smoke-") as temporary:
        os.environ["MPLCONFIGDIR"] = temporary

        import casadi as ca
        import control as ct
        import matplotlib
        import mujoco
        import numpy as np
        import osqp
        import sympy as sp
        from PIL import Image
        from scipy import sparse
        from scipy.integrate import solve_ivp
        from shapely.geometry import Point

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        for module in (ca, ct, matplotlib, mujoco, np, osqp, sp):
            module_path = Path(module.__file__).resolve()
            if not module_path.is_relative_to(agent_env):
                raise RuntimeError(
                    f"Agent dependency loaded outside target environment: {module_path}"
                )

        solution = solve_ivp(lambda _time, value: [-value[0]], (0, 1), [1.0])
        variable = sp.symbols("x")
        assert sp.diff(variable**2, variable) == 2 * variable
        assert ct.ss(
            [[0.0, 1.0], [-1.0, -0.2]], [[0.0], [1.0]], [[1.0, 0.0]], [[0.0]]
        ).nstates == 2
        solver = osqp.OSQP()
        solver.setup(
            P=sparse.csc_matrix([[1.0]]),
            q=np.array([-1.0]),
            A=sparse.csc_matrix([[1.0]]),
            l=np.array([0.0]),
            u=np.array([2.0]),
            verbose=False,
        )
        assert solver.solve().info.status == "solved"
        value = ca.MX.sym("value")
        assert float(ca.Function("square", [value], [value * value])(3)) == 9.0
        assert Point(0, 0).buffer(1).area > 3.0

        figure, axes = plt.subplots()
        axes.plot(solution.t, solution.y[0])
        image = io.BytesIO()
        figure.savefig(image, format="png")
        plt.close(figure)
        assert Image.open(io.BytesIO(image.getvalue())).size[0] > 0

        model = mujoco.MjModel.from_xml_string(
            '<mujoco><worldbody><body pos="0 0 1"><freejoint/>'
            '<geom type="sphere" size=".1"/></body></worldbody></mujoco>'
        )
        data = mujoco.MjData(model)
        mujoco.mj_step(model, data)
        assert data.time > 0

    print("Agent Python environment smoke passed")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: smoke_agent_env.py AGENT_ENV BASE_PYTHON")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
