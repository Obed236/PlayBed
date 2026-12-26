"""Party-specific, viewer-safe projections and reportable content."""
import copy

from room_moderation import HIDDEN_TEXT, account, allowed_text, report_reason, visible_players


def participants(room):
    names=[p["name"] for p in room["players"].values()]
    if room.get("host_name"):
        names.append(room["host_name"])
    return names


def moderated_view(conn, room, raw, key, me):
    # Snapshot functions sometimes assign references to room state. Redaction
    # must only affect this recipient, never mutate scoring or the actual room.
    view=copy.deepcopy(raw)
    players, hidden=visible_players(conn,me,participants(room))
    name_by_key={k:p["name"] for k,p in room["players"].items()}
    keys=list(name_by_key)
    items={}
    if not room["turn"]:
        view.update(moderation=players,moderation_content=[])
        return view,items

    def add(content_id, author, label, value, redact, drawing=False):
        if not value:
            return
        if not drawing and not allowed_text(value,1,240):
            redact()
        if author in hidden:
            redact()
            return
        if account(author) and author!=me:
            preview="Dessin" if drawing else str(value)[:80] if allowed_text(value,1,240) else "Texte bloqué par le filtre"
            items[content_id]={"id":content_id,"name":author,"label":label,"preview":preview,
                "reason":report_reason("PlayBed Party",label,value,drawing=drawing)}

    game=room["game"]
    extra=room.get("extra_party",{})
    group=room.get("group",{})
    social=room.get("social",{})
    if game=="dessin" and view.get("strokes") and isinstance(social.get("artist"),int):
        author=name_by_key[keys[social["artist"]]]
        add("dessin",author,"Dessin de la manche",view["strokes"],
            lambda:view.update(strokes=[],secret=HIDDEN_TEXT),True)
    elif game=="petitbac":
        for i,category in enumerate(view.get("review",[])):
            for entry in category["entries"]:
                add(f"bac:{i}:{entry['seat']}",entry["name"],"Réponse au Petit Bac",entry["text"],
                    lambda entry=entry:entry.update(text=HIDDEN_TEXT,eligible=False))
    elif game in ("mimes","motinterdit"):
        for entry in view.get("guess_review",[]):
            add("guess:"+str(entry["index"]),entry["name"],"Devinette",entry["text"],
                lambda entry=entry:entry.update(text=HIDDEN_TEXT))
    elif game=="verites":
        author=name_by_key.get(extra.get("actor"))
        for i,value in enumerate(view.get("options",[])):
            def redact(i=i):
                view["options"][i]=HIDDEN_TEXT
                if view["phase"]!="vote" and extra.get("lie")==i+1:
                    view["prompt"]="Le mensonge : "+HIDDEN_TEXT
            add(f"truth:{i}",author,"Affirmation",value,redact)
    elif game=="qui":
        author=name_by_key.get(extra.get("actor"))
        for i,question in enumerate(view.get("who_questions",[])):
            add(f"question:{i}",author,"Question",question["text"],
                lambda question=question:question.update(text=HIDDEN_TEXT))
        for i,value in enumerate(view.get("who_guesses",[])):
            add(f"who:{i}",author,"Proposition de personnage",value,
                lambda i=i:view["who_guesses"].__setitem__(i,HIDDEN_TEXT))
    elif game=="telephone":
        stage=extra.get("stage",0)
        order=extra.get("ordered",[])
        if "chain_results" in view:
            for chain_index,chain in enumerate(view["chain_results"]):
                for i,entry in enumerate(chain.get("stages",[])):
                    if entry.get("value"):
                        add(f"chain:{chain_index}:{i}",entry["name"],"Contribution au téléphone dessiné",entry["value"],
                            lambda entry=entry:entry.update(value=None),entry["drawing"])
        elif stage and key in order and extra.get("history"):
            previous=order[(order.index(key)-1)%len(order)]
            value=extra["history"][-1].get(previous)
            if value:
                add(f"chain-live:{stage}",name_by_key[previous],"Contribution au téléphone dessiné",value,
                    (lambda:view.update(strokes=[],secret=HIDDEN_TEXT)) if stage%2 else
                    (lambda:view.update(secret=HIDDEN_TEXT)),stage%2==1)
    elif game=="motcommun" and view.get("phase")!="vote":
        for i,row in enumerate(view["players"]):
            value=extra.get("entries",{}).get(keys[i])
            if value:
                add(f"common:{i}",row["name"],"Mot commun",value,
                    lambda row=row:row.update(detail=HIDDEN_TEXT))
    view.update(moderation=players,moderation_content=[
        {key:value for key,value in item.items() if key!="reason"} for item in items.values()
    ])
    return view,items
