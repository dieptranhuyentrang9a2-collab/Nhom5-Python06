"""Kiểm thử tài khoản, đăng nhập, phân quyền (AuthManager). Chạy: python -m unittest tests.test_auth"""
import os
import tempfile
import unittest


from auth_manager import AuthManager
from task import Task
from json_storage import JsonStorage


class TestAuthManager(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        folder = self._tmp.name
        storage = JsonStorage(os.path.join(folder, "users.json"), os.path.join(folder, "bak"))
        self.auth = AuthManager(storage)

    def tearDown(self):
        self._tmp.cleanup()

    def test_default_admin_created(self):
        self.assertIsNotNone(self.auth.get_user("admin"))

    def test_login_ok_and_wrong_password(self):
        self.assertTrue(self.auth.login("admin", "admin123")[0])
        self.auth.logout()
        ok, msg = self.auth.login("admin", "sai-mat-khau")
        self.assertFalse(ok)
        self.assertEqual(msg, "Tên đăng nhập hoặc mật khẩu không đúng.")   # không lộ sai cái nào
        self.assertFalse(self.auth.login("khong_ton_tai", "x")[0])

    def test_password_is_hashed(self):
        user = self.auth.get_user("admin")
        self.assertNotEqual(user.password_hash, "admin123")
        self.assertNotIn("admin123", str(user.to_dict()))

    def test_register_validation(self):
        self.assertFalse(self.auth.register("an", "123456", "An", "an@gmail.com")[0])       # tên quá ngắn
        self.assertFalse(self.auth.register("binh", "123456", "Bình", "abc@")[0])            # TC03 email sai
        self.assertFalse(self.auth.register("binh", "123", "Bình", "b@gmail.com")[0])        # mật khẩu ngắn
        self.assertFalse(self.auth.register("bi nh", "123456", "Bình", "b@gmail.com")[0])    # có dấu cách
        self.assertTrue(self.auth.register("binh", "123456", "Bình", "b@gmail.com")[0])
        self.assertFalse(self.auth.register("binh", "123456", "Bình 2", "b2@gmail.com")[0])  # TC04 trùng tên
        self.assertFalse(self.auth.register("binh2", "123456", "Bình", "B@gmail.com")[0])    # trùng email

    def test_change_password(self):
        self.auth.login("admin", "admin123")
        self.assertFalse(self.auth.change_password("sai", "newpass1")[0])
        self.assertFalse(self.auth.change_password("admin123", "123")[0])
        self.assertFalse(self.auth.change_password("admin123", "admin123")[0])
        self.assertTrue(self.auth.change_password("admin123", "newpass1")[0])
        self.auth.logout()
        self.assertTrue(self.auth.login("admin", "newpass1")[0])

    def test_permissions(self):
        self.assertFalse(self.auth.has_permission("task.add"))          # chưa đăng nhập
        self.auth.register("binh", "123456", "Bình", "b@gmail.com")
        self.auth.login("binh", "123456")
        self.assertTrue(self.auth.has_permission("task.add"))
        self.assertFalse(self.auth.has_permission("user.manage"))
        self.assertFalse(self.auth.has_permission("project.manage"))
        self.assertFalse(self.auth.delete_user("admin")[0])              # user không được xóa tài khoản
        self.assertFalse(self.auth.change_role("binh", "admin")[0])

    def test_can_delete_task_only_own_for_user(self):
        self.auth.register("binh", "123456", "Bình", "b@gmail.com")
        mine = Task("T001", "P001", "Của tôi", created_by="binh")
        other = Task("T002", "P001", "Của người khác", created_by="admin")
        old = Task("T003", "P001", "Việc cũ không có người tạo")

        self.auth.login("binh", "123456")
        self.assertTrue(self.auth.can_delete_task(mine))
        self.assertFalse(self.auth.can_delete_task(other))
        self.assertFalse(self.auth.can_delete_task(old))
        self.auth.logout()

        self.auth.login("admin", "admin123")
        self.assertTrue(all(self.auth.can_delete_task(t) for t in (mine, other, old)))
        self.auth.logout()
        self.assertFalse(self.auth.can_delete_task(mine))

    def test_lock_and_unlock_account(self):
        self.auth.register("binh", "123456", "Bình", "b@gmail.com")
        self.auth.login("admin", "admin123")
        self.assertTrue(self.auth.set_locked("binh", True)[0])
        self.assertTrue(self.auth.get_user("binh").locked)
        self.assertFalse(self.auth.set_locked("admin", True)[0])      # không tự khóa mình
        self.auth.logout()
        ok, msg = self.auth.login("binh", "123456")                   # đúng mật khẩu vẫn bị chặn
        self.assertFalse(ok)
        self.assertIn("khóa", msg)
        self.auth.login("admin", "admin123")
        self.auth.set_locked("binh", False)
        self.auth.logout()
        self.assertTrue(self.auth.login("binh", "123456")[0])

    def test_only_admin_can_lock(self):
        self.auth.register("binh", "123456", "Bình", "b@gmail.com")
        self.auth.login("binh", "123456")
        self.assertFalse(self.auth.set_locked("admin", True)[0])

    def test_locked_flag_persisted_and_old_data_readable(self):
        self.auth.login("admin", "admin123")
        self.auth.register("binh", "123456", "Bình", "b@gmail.com")
        self.auth.set_locked("binh", True)
        self.auth.reload()
        self.assertTrue(self.auth.get_user("binh").locked)
        from user import User
        old = User.from_dict({"id": "U9", "username": "cu", "full_name": "Cũ", "email": "c@x.com"})
        self.assertFalse(old.locked)                                  # dữ liệu cũ không có trường locked

    def test_permissions_table_lives_in_config(self):
        import config
        self.assertIn("log.view", config.PERMISSIONS["admin"])
        self.assertNotIn("log.view", config.PERMISSIONS["user"])
        self.assertIn("task.comment", config.PERMISSIONS["user"])

    def test_admin_cannot_delete_or_demote_self(self):
        self.auth.login("admin", "admin123")
        self.assertFalse(self.auth.delete_user("admin")[0])
        self.assertFalse(self.auth.change_role("admin", "user")[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
