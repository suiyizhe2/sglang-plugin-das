# Copyright (c) 2026 Hygon Information Technology Co., Ltd.
# SPDX-License-Identifier: Apache-2.0

import ast
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "hcu_sglang/multimodal/glm5next/video_processing_glm5next.py"
)
DOCSTRING = "Legacy base video processor documentation."


class BaseVideoProcessor:
    pass


def add_start_docstrings(*parts):
    def decorate(cls):
        cls.__doc__ = "".join(parts)
        return cls

    return decorate


def load_processor(*, docstring_present, base_present=True):
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    imports = [
        node
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        and node.module in {"transformers", "transformers.video_processing_utils"}
    ]
    processor = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "Glm5nextVideoProcessor"
    )
    processor.body = [ast.Pass()]
    boundary = ast.fix_missing_locations(
        ast.Module(body=[*imports, processor], type_ignores=[])
    )
    video_utils = ModuleType("transformers.video_processing_utils")
    if docstring_present:
        video_utils.BASE_VIDEO_PROCESSOR_DOCSTRING = DOCSTRING
    if base_present:
        video_utils.BaseVideoProcessor = BaseVideoProcessor
    transformers = ModuleType("transformers")
    transformers.video_processing_utils = video_utils
    namespace = {"add_start_docstrings": add_start_docstrings}
    with patch.dict(
        sys.modules,
        {"transformers": transformers, "transformers.video_processing_utils": video_utils},
    ):
        exec(compile(boundary, str(SOURCE), "exec"), namespace)
    return namespace["Glm5nextVideoProcessor"]


class VideoDocstringCompatTests(unittest.TestCase):
    def test_exported_docstring_is_preserved(self):
        processor = load_processor(docstring_present=True)
        self.assertIn(DOCSTRING, processor.__doc__)
        self.assertEqual(processor.__bases__, (BaseVideoProcessor,))

    def test_missing_optional_docstring_is_supported(self):
        processor = load_processor(docstring_present=False)
        self.assertNotIn(DOCSTRING, processor.__doc__)
        self.assertIn("patch_size", processor.__doc__)
        self.assertEqual(processor.__bases__, (BaseVideoProcessor,))

    def test_missing_required_base_class_still_raises(self):
        with self.assertRaisesRegex(ImportError, "BaseVideoProcessor"):
            load_processor(docstring_present=False, base_present=False)


if __name__ == "__main__":
    unittest.main()
