from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_lifetime_policy


class CheckLifetimePolicyTests(unittest.TestCase):
    def test_unique_aliases_extracts_unique_vk_aliases(self) -> None:
        text = """
        using UniqueVkDevice = UniqueVkHandle<VkDevice, VkDeviceDeleter>;
        using UniqueVkFence = UniqueVkHandle<VkFence, VkFenceDeleter>;
        """
        self.assertEqual(check_lifetime_policy.unique_aliases(text), ["UniqueVkDevice", "UniqueVkFence"])

    def test_missing_doc_and_contract_aliases_are_reported(self) -> None:
        aliases = ["UniqueVkDevice", "UniqueVkFence"]
        self.assertEqual(check_lifetime_policy.missing_doc_aliases(aliases, "`UniqueVkDevice`"), ["UniqueVkFence"])
        self.assertEqual(
            check_lifetime_policy.missing_contract_aliases(aliases, "vksample::UniqueVkFence"),
            ["UniqueVkDevice"],
        )

    def test_unauthorized_destroy_calls_rejects_destroy_outside_deleters(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "Bad.cpp"
            source.parent.mkdir(parents=True)
            source.write_text("void f() { f->DestroyFence(device, fence, nullptr); DestroyWindow(hwnd); }\n", encoding="utf-8")

            findings = check_lifetime_policy.unauthorized_destroy_calls(root)

            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["call"], "DestroyFence")

    def test_unauthorized_destroy_calls_allows_central_deleter_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "VulkanRendererUtils.cpp"
            source.parent.mkdir(parents=True)
            source.write_text("void f() { f->DestroyFence(device, fence, nullptr); }\n", encoding="utf-8")

            self.assertEqual(check_lifetime_policy.unauthorized_destroy_calls(root), [])


if __name__ == "__main__":
    unittest.main()
