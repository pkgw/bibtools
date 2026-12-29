import unittest

from bibtools import db


class PublicationEditTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.BibDB(":memory:")
        self.addCleanup(self.conn.close)
        with db.datastream("schema.sql") as schema:
            self.conn.executescript(schema.read().decode("utf-8"))
        self.pub = self.conn.learn_pub(
            dict(title="Original", nicknames=["first"], authors=["Alice Smith"])
        )
        self.conn.learn_pub(dict(title="Other", nicknames=["taken"]))
        self.conn.commit()

    def publication_rows(self):
        return {
            table: list(self.conn.execute("SELECT * FROM " + table + " ORDER BY rowid"))
            for table in ("pubs", "nicknames", "authors", "author_names")
        }

    def test_duplicate_nickname_leaves_original_record_intact(self):
        self.conn.learn_pub(dict(title="Pending", nicknames=["pending"]))
        before = self.publication_rows()
        with self.assertRaisesRegex(SystemExit, "duplicated pub nickname"):
            self.conn.update_pub(
                self.pub,
                dict(title="Revised", nicknames=["new", "taken"], authors=["Bob Lee"]),
            )
        self.assertEqual(self.publication_rows(), before)

    def test_successful_edit_stays_in_callers_transaction(self):
        updated = self.conn.update_pub(
            self.pub, dict(title="Revised", nicknames=["new"])
        )
        self.assertEqual(updated.title, "Revised")
        self.assertEqual(self.conn.choose_pub_nickname(self.pub.id), "new")
        self.conn.rollback()
        self.assertEqual(self.conn.choose_pub_nickname(self.pub.id), "first")
