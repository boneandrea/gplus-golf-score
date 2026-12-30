def score_name_key(name):
    return name.strip().replace(" ", "").replace("\u3000", "")


class ScoreUsers:
    def __init__(self, db):
        self.by_id = {str(user["_id"]): user for user in db.user.find()}
        self.by_name = {score_name_key(user["name"]): user for user in self.by_id.values()}

    def resolve(self, score):
        user = self.by_id.get(score.get("user_id"))
        name = score.get("name")
        if user is None and name:
            user = self.by_name.get(score_name_key(name))
        return user

    def add_display_names(self, game):
        for score in game["scores"]:
            user = self.resolve(score)
            if user is not None:
                score["name"] = user["name"]
            elif not score.get("name"):
                raise ValueError(f"スコアのユーザ名を解決できません: {score.get('user_id')!r}")
        return game
