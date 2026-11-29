"""Kiểm thử phần mở rộng: API, sinh dữ liệu mẫu, xuất báo cáo, tiện ích."""
import csv
import json
import os
import tempfile
import unittest

from api_service import ApiService
from json_storage import JsonStorage
from report_exporter import ReportExporter
from sample_data_generator import SampleDataGenerator
from task import Task
from env_info import EnvInfo


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.backups = os.path.join(self.tmp.name, "backups")
        self.cache = JsonStorage(os.path.join(self.tmp.name, "cache.json"), self.backups)

    def test_api_clean_normalizes_records(self):
        rows = ApiService._clean([
            {"id": 1, "title": "  hello   world ", "completed": True, "userId": 2},
            {"id": 2, "title": "   ", "completed": False},
            "bad row",
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Hello world")
        self.assertEqual(rows[0]["status"], "done")
        self.assertEqual(rows[0]["assignee"], "trang")

    def test_api_clean_empty_or_invalid(self):
        self.assertEqual(ApiService._clean(None), [])
        self.assertEqual(ApiService._clean([{}, {"title": None}]), [])

    def test_api_fallback_to_cache(self):
        self.cache.save([{"title": "cached"}])
        service = ApiService(self.cache, url="http://127.0.0.1:1", timeout=0.1)
        self.assertEqual(service.fetch(1)[0]["title"], "cached")
        self.assertEqual(service.last_source, "cache")

    def test_api_import_into_manager(self):
        from task_manager import TaskManager
        from project_manager import ProjectManager
        projects = ProjectManager(JsonStorage(os.path.join(self.tmp.name, "p.json"), self.backups))
        project = projects.add_project("API test")
        tasks = TaskManager(JsonStorage(os.path.join(self.tmp.name, "t.json"), self.backups))
        service = ApiService(self.cache)
        service._download = lambda limit: [{"id": 1, "title": "Imported", "completed": False}]
        self.assertEqual(service.import_to_manager(tasks, project.id, 1), 1)
        self.assertEqual(tasks.get_all()[0].title, "Imported")

    def test_sample_generator_reproducible(self):
        a = SampleDataGenerator(seed=7).generate_tasks(5)
        b = SampleDataGenerator(seed=7).generate_tasks(5)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 5)

    def test_sample_generator_rejects_bad_count(self):
        with self.assertRaises(ValueError):
            SampleDataGenerator().generate_tasks(-1)

    def test_sample_generator_requires_project(self):
        with self.assertRaises(ValueError):
            SampleDataGenerator().generate_tasks(1, project_ids=[])

    def test_export_csv(self):
        exporter = ReportExporter(os.path.join(self.tmp.name, "exports"))
        task = Task("T001", "P001", "Việc mẫu")
        path = exporter.export_csv([task], "tasks.csv")
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["title"], "Việc mẫu")

    def test_export_json(self):
        exporter = ReportExporter(os.path.join(self.tmp.name, "exports"))
        path = exporter.export_json([Task("T001", "P001", "Việc mẫu")], "tasks.json")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)[0]["id"], "T001")

    def test_export_summary(self):
        exporter = ReportExporter(os.path.join(self.tmp.name, "exports"))
        path = exporter.export_summary_text({"total": 0, "overdue": 0}, "summary.txt")
        with open(path, encoding="utf-8") as f:
            self.assertIn("BÁO CÁO TỔNG HỢP", f.read())

    def test_environment_info(self):
        info = EnvInfo.format_info()
        self.assertTrue(isinstance(info, str) and info.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
