from collections import defaultdict
from datetime import datetime, timezone
import sys

from database import database
from score_users import ScoreUsers


def change_year(db, new_year):
    users = ScoreUsers(db)
    gross_by_user = defaultdict(list)
    unresolved = set()
    for game in get_data_by_target_year(db["score"], new_year):
        for score in game["scores"]:
            user = users.resolve(score)
            if user is None:
                unresolved.add(score.get("user_id")
                               or score.get("name") or "(不明)")
                continue
            gross_by_user[str(user["_id"])].append(int(score["gross"]))

    for player in sorted(unresolved):
        print(f"{player} is not found")

    now = datetime.now(timezone.utc)
    for user_id, grosses in gross_by_user.items():
        user = users.by_id[user_id]
        average = sum(grosses) / len(grosses)
        new_hdcp = int((average - 72) * 0.7)
        print(f"{user['name']}: {user['hdcp']} -> NEW {new_hdcp}")
        db["user"].update_one(
            {"_id": user["_id"], "hdcp": {"$ne": new_hdcp}},
            {"$set": {"hdcp": new_hdcp, "updated_at": now}},
        )


def get_data_by_target_year(score, new_year):
    year = new_year - 1
    return score.find({
        "date": {
            "$gte": datetime(year, 1, 1),
            "$lt": datetime(year + 1, 1, 1),
        }
    })


def main():
    if len(sys.argv) == 1:
        cmd = sys.argv[0]
        print(f"Usage: {cmd} newyear. exit.")
        print(f"昨年->新年の切り替え。参照するのは昨年の全データ")
        return

    new_year = int(sys.argv[1])
    for _ in range(5):
        input(f"{new_year} の年度切り替えです。OK? || ctrl-c")

    with database().connect_db() as client:
        change_year(client["score"], new_year)


if __name__ == "__main__":
    main()
