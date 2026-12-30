from datetime import datetime, date, timezone
from functools import cached_property
import sys
from util import *
from database import *
from score_users import ScoreUsers, score_name_key


class hdcp:
    db = None

    def __init__(self):
        self.client = database().connect_db()
        self.db = self.client["score"]

    def log(self, *msg):
        if self.verbose:
            print(*msg)

    @cached_property
    def users(self):
        return ScoreUsers(self.db)

    def update_html(self, template):
        members = sorted(self.users.by_id.values(),
                         key=lambda x: (x["hdcp"]))
        year = date.today().year
        result = template.render(
            title=f"HDCP: 水曜ゴルフGP {year}",
            year=year,
            msg="",
            members=members,
        )

        dir = "docs/%s" % year

        if os.path.isdir(dir):
            pass
        else:
            os.mkdir(dir)

        path = "%s/hdcp.html" % dir

        with open(path, 'w') as f:
            f.write(result)

        # 5回未満の人は再計算
        self.update_hdcp()

    def update_hdcp(self):
        candidates = self.find_members_with_less_than_5games()
        for member in candidates:
            average = self.calculate_average_for_member(member)
            hdcp = self.calc_hdcp(average)
            hdcp_in_db = self.users.by_name.get(score_name_key(member["name"]))
            member["hdcp"] = hdcp
            if hdcp_in_db == None:
                self.create_new_member(member)
            else:
                self.update_member(member, hdcp_in_db)
        # - [x] calculate_average for each member
        # - [ ] use smaller value
        # - [ ] save

    def calculate_average_for_member(self, member):
        print("-------------")
        year = date.today().year
        games = self.collect_score({
            "date":
            {
                "$gte": datetime(year - 1, 1, 1),
            }
        })
        gross = 0
        for game in games:
            for score in game["scores"]:
                if member["name"] == score["name"]:
                    gross += score["gross"]

        average = gross / member["count"]
        return average

    def create_new_member(self, member):
        name = score_name_key(member["name"])
        now = datetime.now(timezone.utc)
        print("CREATE MEMBER:", name)
        self.db.user.update_one(
            {"name": name},
            {"$setOnInsert": {"hdcp": member["hdcp"], "created_at": now, "updated_at": now}},
            upsert=True,
        )

    def update_member(self, member, before):
        del (member["count"])

        top3 = self.is_top3(member)
        print(member, before)
        if top3:
            print("================================> TOP3 update")
            hdcp = min(member["hdcp"], before["hdcp"])
        else:
            hdcp = member["hdcp"]

        print(before["_id"], before["name"], "==>", hdcp)

    def is_top3(self, member):
        return self.get_rank_today(member) <= 3

    def get_rank_today(self, member):
        last_game = self.get_last_game()
        sorted_result = sorted(
            last_game["scores"], key=lambda x: float(x["net"]))
        rank = 1
        found_rank = None
        for m in sorted_result:
            # print("rank", rank, m["name"],m["net"])
            if member["name"] == m["name"]:
                found_rank = rank
                break
            rank += 1
        return rank

    def calc_hdcp(self, average):
        return int((average - 72) * 0.7)

    def collect_score(self, query={}):
        default_query = self.default_query()
        default_query.update(query)
        return [self.users.add_display_names(game) for game in self.db.score.find(default_query)]

    def default_query(self):
        year = date.today().year
        return {
            "date":
            {
                "$gte": datetime(year, 1, 1),
                "$lt": datetime(year + 1, 1, 1)
            }
        }

    def find_members_with_less_than_5games(self):
        print("5回以下の人を以下から選択:")
        return self.count_games_by_player()

    def get_last_game(self):
        game = self.db.score.find_one(sort=[("date", -1)])
        return self.users.add_display_names(game)

    def find_members_last_game(self):
        last_game = self.get_last_game()
        members = list(map(lambda x: x["name"], last_game["scores"]))
        print(members)
        return members

    def count_games_by_player(self):
        year = date.today().year
        games = self.collect_score({
            "date":
            {
                "$gte": datetime(year - 1, 1, 1),
            }
        })
        members = self.find_members_last_game()
        target_members = {}
        for game in games:
            for name in members:
                if len(list(filter(lambda x: x["name"] == name, game["scores"]))) > 0:
                    if name not in target_members:
                        target_members[name] = 1
                    else:
                        target_members[name] += 1

        less_members = []
        for name, count in target_members.items():
            if count <= 5:
                less_members.append({"name": name, "count": count})

        return less_members


if __name__ == "__main__":

    x = total()
    x.set_best_gross()
    x.count_prizes()
    x.sort_by_gross()
