"""Kiểm thử Task, Validator, JsonStorage (khôi phục/sao lưu) và TaskManager mở rộng.

Chạy: python -m unittest tests.test_features -v   (không ghi vào data/ thật)
"""
import json
import os
import tempfile
import unittest


from task_manager import TaskManager
from task import Task
from sample_data_generator import SampleDataGenerator
from validator import Validator
from json_storage import JsonStorage


class TestValidator(unittest.TestCase):
    def test_date(self):
        self.assertTrue(Validator.is_valid_date("2026-11-20"))
        self.assertFalse(Validator.is_valid_date("2026-02-31"))      # TC06
        self.assertFalse(Validator.is_valid_date("20-11-2026"))
        self.assertFalse(Validator.is_valid_date("abc"))
        self.assertFalse(Validator.is_valid_date(None))

    def test_username_email_taskid(self):
        self.assertTrue(Validator.is_valid_username("an_01"))
        self.assertFalse(Validator.is_valid_username("a b"))
        self.assertFalse(Validator.is_valid_username("ab"))
        self.assertTrue(Validator.is_valid_email("ten@gmail.com"))
        self.assertFalse(Validator.is_valid_email("abc@"))
        self.assertTrue(Validator.is_valid_task_id("T001"))
        self.assertFalse(Validator.is_valid_task_id("X001"))


class TestTaskValidation(unittest.TestCase):
    def test_title_limits(self):
        self.assertEqual(len(Task("T001", "P1", "a" * 100).title), 100)    # TC07: 100 ký tự OK
        with self.assertRaises(ValueError):
            Task("T001", "P1", "a" * 101)                                   # 101 ký tự lỗi
        with self.assertRaises(ValueError):
            Task("T001", "P1", "   ")                                       # TC05 rỗng

    def test_invalid_fields(self):
        for kwargs in ({"status": "abc"}, {"priority": "abc"}, {"due_date": "2026-02-31"}):
            with self.assertRaises(ValueError):
                Task("T001", "P1", "x", **kwargs)

    def test_empty_due_date_means_no_deadline(self):
        self.assertIsNone(Task("T001", "P1", "x", due_date="").due_date)
        self.assertFalse(Task("T001", "P1", "x").is_overdue())

    def test_overdue(self):
        self.assertTrue(Task("T001", "P1", "x", due_date="2000-01-01").is_overdue())
        self.assertFalse(Task("T001", "P1", "x", due_date="2000-01-01", status="done").is_overdue())

    def test_old_json_without_created_by(self):
        task = Task.from_dict({"id": "T001", "project_id": "P1", "title": "cũ"})
        self.assertEqual(task.created_by, "")


class TestJsonStorage(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "data.json")
        self.storage = JsonStorage(self.path, os.path.join(self._tmp.name, "bak"))

    def tearDown(self):
        self._tmp.cleanup()

    def test_missing_file_returns_empty(self):                              # TC11
        self.assertEqual(self.storage.load(), [])

    def test_vietnamese_not_escaped(self):
        self.storage.save([{"t": "Tiếng Việt"}])
        with open(self.path, encoding="utf-8") as f:
            self.assertIn("Tiếng Việt", f.read())

    def test_empty_file_restores_from_backup(self):                         # TC12
        self.storage.save([{"a": 1}])
        self.storage.save([{"a": 1}, {"a": 2}])     # lần lưu thứ 2 tự tạo backup của bản trước
        open(self.path, "w").close()                # 0 byte
        data = self.storage.load()
        self.assertEqual(data, [{"a": 1}])
        self.assertEqual(self.storage.load(), [{"a": 1}])    # đã ghi lại file chính

    def test_corrupted_file_restores_from_backup(self):                     # TC13
        self.storage.save([{"a": 1}])
        self.storage.save([{"a": 2}])
        with open(self.path, "w", encoding="utf-8") as f:
            f.write('[{"a": 2}')                    # thiếu dấu đóng
        self.assertEqual(self.storage.load(), [{"a": 1}])

    def test_corrupted_without_backup_does_not_crash(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{hỏng")
        self.assertEqual(self.storage.load(), [])

    def test_save_does_not_overwrite_good_backup_with_corrupted_file(self):
        self.storage.save([{"a": 1}])
        self.storage.save([{"a": 2}])               # bak = a1
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{hỏng")
        self.storage.save([{"a": 3}])               # file hiện tại hỏng -> KHÔNG được backup
        with open(os.path.join(self._tmp.name, "bak", "data.json.bak"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"a": 1}])

    def test_no_tmp_file_left(self):
        self.storage.save([1, 2, 3])
        self.assertFalse(os.path.exists(self.path + ".tmp"))


class TestTaskManagerExtended(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        storage = JsonStorage(os.path.join(self._tmp.name, "t.json"), os.path.join(self._tmp.name, "bak"))
        self.tm = TaskManager(storage)
        self.tm.add_task("P001", "Viết báo cáo", assignee="an", priority="high", labels=["Docs"])
        self.tm.add_task("P001", "Sửa lỗi đăng nhập", assignee="binh", status="doing", labels=["Bug"])
        self.tm.add_task("P002", "Thiết kế logo", assignee="an", status="done", due_date="2000-01-01")
        self.tm.add_task("P002", "Việc chưa giao", due_date="2000-01-01")

    def tearDown(self):
        self._tmp.cleanup()

    def test_find_multiple_criteria(self):
        self.assertEqual(len(self.tm.find()), 4)                            # không tiêu chí = tất cả
        self.assertEqual(len(self.tm.find(assignee="an")), 2)
        self.assertEqual(len(self.tm.find(assignee="an", status="done")), 1)
        self.assertEqual(len(self.tm.find(keyword="BÁO CÁO")), 1)           # không phân biệt hoa thường
        self.assertEqual(len(self.tm.find(label="Bug")), 1)
        self.assertEqual(len(self.tm.find(project_id="P002")), 2)
        self.assertEqual(self.tm.find(keyword="không-có-gì"), [])           # TC10

    def test_statistics_with_assignee(self):
        stats = self.tm.statistics()
        self.assertEqual(stats["total"], 4)
        self.assertEqual((stats["todo"], stats["doing"], stats["done"]), (2, 1, 1))
        self.assertEqual(stats["overdue"], 1)                               # việc done quá hạn không tính
        self.assertEqual(stats["by_assignee"], {"an": 2, "binh": 1, "(chưa phân công)": 1})

    def test_statistics_empty_no_error(self):                               # TC15
        stats = self.tm.statistics(tasks=[])
        self.assertEqual(stats["total"], 0)
        self.assertEqual(stats["by_assignee"], {})

    def test_update_is_atomic(self):
        task = self.tm.get_by_id("T001")
        with self.assertRaises(ValueError):
            self.tm.update_task("T001", title="Tiêu đề mới", due_date="2026-02-31")
        self.assertEqual(task.title, "Viết báo cáo")                        # không bị đổi nửa vời

    def test_update_unknown_field_and_missing_task(self):
        with self.assertRaises(ValueError):
            self.tm.update_task("T001", khong_co="x")
        self.assertFalse(self.tm.update_task("T999", title="x"))

    def test_unassign_user(self):
        self.assertEqual(self.tm.unassign_user("an"), 2)
        self.assertEqual(self.tm.get_by_id("T001").assignee, "")

    def test_delete_by_project(self):
        self.assertEqual(self.tm.delete_by_project("P002"), 2)
        self.assertEqual(len(self.tm.get_all()), 2)

    def test_data_persisted_and_corrupt_record_skipped(self):
        path = os.path.join(self._tmp.name, "t.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data.append({"id": "T099", "project_id": "P1", "title": "", "status": "abc"})   # bản ghi hỏng
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        reloaded = TaskManager(JsonStorage(path, os.path.join(self._tmp.name, "bak")))
        self.assertEqual(len(reloaded.get_all()), 4)                       # bỏ qua bản ghi hỏng, không sập


class TestCommentsSortReload(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "t.json")
        self.storage = JsonStorage(self.path, os.path.join(self._tmp.name, "bak"))
        self.tm = TaskManager(self.storage)
        self.tm.add_task("P1", "Việc B", priority="low", due_date="2026-12-20", status="done")
        self.tm.add_task("P1", "Việc A", priority="high", due_date="2026-12-01", status="todo")
        self.tm.add_task("P1", "Việc C", priority="medium", status="doing")      # không có hạn

    def tearDown(self):
        self._tmp.cleanup()

    def test_add_comment_saved_to_file(self):
        self.assertTrue(self.tm.add_comment("T001", "an", "  Nhớ dùng grid  "))
        reloaded = TaskManager(JsonStorage(self.path, os.path.join(self._tmp.name, "bak")))
        comment = reloaded.get_by_id("T001").comments[0]
        self.assertEqual((comment["user"], comment["text"]), ("an", "Nhớ dùng grid"))
        self.assertFalse(self.tm.add_comment("T999", "an", "x"))

    def test_add_comment_rejects_empty(self):
        for text in ("", "   ", None):
            with self.assertRaises(ValueError):
                self.tm.add_comment("T001", "an", text)

    def test_sort_tasks(self):
        ids = lambda tasks: [t.id for t in tasks]
        everything = self.tm.get_all()
        self.assertEqual(ids(self.tm.sort_tasks(everything, "due_date")), ["T002", "T001", "T003"])  # trống cuối
        self.assertEqual(ids(self.tm.sort_tasks(everything, "priority")), ["T002", "T003", "T001"])  # cao -> thấp
        self.assertEqual(ids(self.tm.sort_tasks(everything, "status")), ["T002", "T003", "T001"])    # theo cột
        self.assertEqual(ids(self.tm.sort_tasks(everything, "title")), ["T002", "T001", "T003"])
        with self.assertRaises(ValueError):
            self.tm.sort_tasks(everything, "khong_co")

    def test_reload_picks_up_file_changes(self):
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data[:1], f)
        self.tm.reload()
        self.assertEqual(len(self.tm.get_all()), 1)


class TestProjectMembers(unittest.TestCase):
    def test_remove_member_everywhere_and_reload(self):
        from project_manager import ProjectManager
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "p.json")
            pm = ProjectManager(JsonStorage(path, os.path.join(folder, "bak")))
            p1, p2 = pm.add_project("A"), pm.add_project("B")
            pm.add_member(p1.id, "an"); pm.add_member(p2.id, "an"); pm.add_member(p2.id, "binh")
            self.assertTrue(pm.remove_member_everywhere("an"))
            self.assertEqual((pm.get_by_id(p1.id).members, pm.get_by_id(p2.id).members), ([], ["binh"]))
            self.assertFalse(pm.remove_member_everywhere("khong_co"))
            with open(path, "w", encoding="utf-8") as f:
                f.write("[]")
            pm.reload()
            self.assertEqual(pm.get_all(), [])


class TestSampleData(unittest.TestCase):
    def test_same_seed_same_data_and_created_by(self):
        a = SampleDataGenerator(seed=1).generate_tasks(5)
        b = SampleDataGenerator(seed=1).generate_tasks(5)
        self.assertEqual(a, b)
        self.assertTrue(all(t["created_by"] == t["assignee"] for t in a))


if __name__ == "__main__":
    unittest.main(verbosity=2)
