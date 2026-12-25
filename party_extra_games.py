"""Additional interactive Party games, with server-owned private stages."""
from collections import Counter
import secrets
from party_group_games import normalize
from party_social_games import valid_strokes

RNG=secrets.SystemRandom()
EXTRA_PARTY={
    "verites": ("Deux vérités, un mensonge", 3, 60, "Écris deux vérités et un mensonge sur toi. Les autres doivent identifier le mensonge."),
    "qui": ("Qui suis-je ?", 3, 75, "Un joueur doit deviner le personnage caché en posant des questions fermées au groupe."),
    "telephone": ("Téléphone dessiné", 3, 45, "Une phrase circule de dessin en devinette. Chaque joueur ne voit que la contribution précédente."),
    "motcommun": ("Mot commun", 2, 25, "Écris spontanément un mot associé au thème. Plus vous êtes nombreux à choisir le même mot, plus vous marquez."),
    "jamais": ("Je n’ai jamais", 2, 20, "Réponds aux situations légères si tu le souhaites, ou passe. Seuls les résultats anonymes du groupe sont affichés."),
    "village": ("Village nocturne", 5, 65, "La nuit, les loups, la voyante et le protecteur agissent en secret. Le jour, le village discute et élimine un suspect."),
}
CHARACTERS=["Mario","Spider-Man","Batman","Astérix","Sherlock Holmes","Cendrillon","Pikachu","Dora l'exploratrice",
            "Harry Potter","Shrek","Tintin","Mickey","Superman","Aladin","Peter Pan","Bob l'éponge",
            "Wonder Woman","Le Petit Prince","Homer Simpson","Sonic","Elsa","Robin des Bois","Mulan","Hercule"]
WORDS=["Un chat sur une trottinette","Une pizza sur une île","Une tortue avec un chapeau","Un robot en vacances",
       "Un astronaute à vélo","Un panda qui joue du piano","Une poule sous un parapluie","Un train dans les nuages",
       "Un dragon en cuisine","Une fusée avec des ailes","Un singe au cinéma","Un pingouin avec une guitare",
       "Un chien sur une planche de surf","Une girafe dans une baignoire","Un fantôme en rollers",
       "Une grenouille avec une couronne","Un crocodile dans une montgolfière","Une vache dans un hélicoptère",
       "Un lapin avec des lunettes","Un éléphant sous une tente","Un bateau avec un drapeau",
       "Un clown à bicyclette","Un cactus au bord de la mer","Une licorne devant un château","Un poisson en costume"]
ASSOCIATIONS=["Vacances","Anniversaire","Hiver","Cinéma","Petit-déjeuner","Plage","Musique","Nature","Voyage","Cuisine",
              "Jeux vidéo","Sport","Nuit","École","Amitié","Fête","Café","Montagne","Pluie","Ville","Forêt","Maison"]
NEVER=["J'ai déjà chanté sous la douche.", "J'ai déjà oublié pourquoi j'étais entré dans une pièce.",
       "J'ai déjà mis des chaussettes différentes sans le remarquer.", "J'ai déjà raté un bus en courant.",
       "J'ai déjà inventé une danse ridicule.", "J'ai déjà mangé un dessert au petit-déjeuner.",
       "J'ai déjà regardé deux fois le même film dans la journée.", "J'ai déjà parlé à une plante.",
       "J'ai déjà perdu une partie en promettant de gagner.", "J'ai déjà ri à un moment inattendu.",
       "J'ai déjà raté une recette très simple.", "J'ai déjà fait semblant de connaître les paroles d'une chanson.",
       "J'ai déjà oublié le nom d'un personnage juste après le film.", "J'ai déjà essayé un sport pour la première fois sans comprendre les règles.",
       "J'ai déjà acheté quelque chose uniquement à cause de son joli emballage.", "J'ai déjà confondu deux personnages de fiction.",
       "J'ai déjà repris une part de gâteau en disant que c'était la dernière.", "J'ai déjà gagné à pierre-feuille-ciseaux trois fois de suite."]


def text(value, limit=60):
    if not isinstance(value,str) or len(value)>limit: return None
    # The shared validator rejects control/format characters; long statements
    # use the same rules without truncating the user's actual input.
    import unicodedata
    if any(unicodedata.category(c).startswith("C") for c in value): return None
    result=" ".join(value.split())
    return result if normalize(result) else None


def prepare_extra(room, now):
    game=room["game"]; turn=room["turn"]; keys=list(room["players"])
    if turn==1 and game in ("qui","motcommun","jamais"):
        bank={"qui":CHARACTERS,"motcommun":ASSOCIATIONS,"jamais":NEVER}[game]
        room["extra_deck"]=RNG.sample(bank,5)
    d=room["extra_party"]={}
    if game=="verites":
        d.update(actor=keys[room["order"][(turn-1)%len(keys)]], statements=None, lie=None)
    elif game=="qui":
        actor=keys[room["order"][(turn-1)%len(keys)]]
        d.update(actor=actor, character=room["extra_deck"][turn-1], questions=[], guesses=[], won=False, checked=False)
    elif game=="telephone":
        d.update(stage=0, ordered=RNG.sample(keys,len(keys)), originals=dict(zip(keys,RNG.sample(WORDS,len(keys)))), history=[], entries={})
    elif game=="motcommun":
        d.update(prompt=room["extra_deck"][turn-1], entries={})
    elif game=="jamais":
        d.update(prompt=room["extra_deck"][turn-1], entries={})
    elif game=="village":
        shuffled=RNG.sample(keys,len(keys)); wolves=max(1,len(keys)//4)
        roles={key:"Villageois" for key in shuffled}
        for key in shuffled[:wolves]: roles[key]="Loup"
        roles[shuffled[wolves]]="Voyante"; roles[shuffled[wolves+1]]="Protecteur"
        d.update(roles=roles,alive=keys.copy(),stage="night",day=1,entries={},finished=None,last="La première nuit commence.",visions={})


def extra_reveal(room, now):
    game,d=room["game"],room["extra_party"]
    if game=="telephone": return d["stage"]==4
    if game=="village": return bool(d["finished"])
    if game=="verites":
        return now>=room["deadline"] or (d["statements"] is not None and len(room["votes"])==len(room["players"]))
    if game=="qui": return d["won"] or now>=room["deadline"]
    return now>=room["deadline"] or len(d["entries"])==len(room["players"])


def village_targets(d,key):
    role=d["roles"].get(key)
    if key not in d["alive"]: return []
    if d["stage"]=="night":
        if role=="Loup": return [p for p in d["alive"] if d["roles"][p]!="Loup"]
        if role=="Voyante": return [p for p in d["alive"] if p!=key]
        if role=="Protecteur": return list(d["alive"])
        return []
    return [p for p in d["alive"] if p!=key]


def village_advance(room, now):
    d=room["extra_party"]; players=room["players"]; alive=d["alive"]
    def unique_max(values):
        counts=Counter(values); maximum=max(counts.values(),default=0)
        leaders=[k for k,v in counts.items() if v==maximum]
        return leaders[0] if len(leaders)==1 else None
    if d["stage"]=="night":
        victim=unique_max(v for k,v in d["entries"].items() if d["roles"][k]=="Loup")
        protected={v for k,v in d["entries"].items() if d["roles"][k]=="Protecteur"}
        for k,v in d["entries"].items():
            if d["roles"][k]=="Voyante": d["visions"][k]=[players[v]["name"],d["roles"][v]=="Loup"]
        if victim and victim not in protected and victim in alive:
            alive.remove(victim); d["last"]="Au matin, "+players[victim]["name"]+" est éliminé."
        else: d["last"]="Au matin, tout le village a survécu."
        d["stage"]="day"; room["deadline"]=now+65
    else:
        victim=unique_max(d["entries"].values())
        if victim and victim in alive:
            alive.remove(victim); d["last"]=players[victim]["name"]+" est éliminé par le vote du village."
        else: d["last"]="Aucun joueur éliminé : vote à égalité ou sans réponse."
        d["stage"]="night"; d["day"]+=1; room["deadline"]=now+35
    d["entries"]={}
    wolves=sum(d["roles"][key]=="Loup" for key in alive)
    if not wolves: d["finished"]="Village"
    elif wolves>=len(alive)-wolves: d["finished"]="Loups"


def chain_advance(room,now):
    d=room["extra_party"]
    # Preserve only the contributions of this stage; missing participants
    # are represented explicitly and never fabricated.
    d["history"].append(d["entries"])
    d["entries"]={}; d["stage"]+=1
    room["deadline"]=now+45


def extra_view(room,view,key,now,reveal):
    game,d=room["game"],room["extra_party"]; keys=list(room["players"]); rows=view["players"]
    view.update(group_game=game,can_vote=False,mine=None)
    if game=="verites":
        actor=d["actor"]
        view.update(prompt=room["players"][actor]["name"]+" prépare ses trois affirmations." if d["statements"] is None else "Laquelle est le mensonge ?", group_actor=key==actor)
        if not reveal:
            if key==actor and d["statements"] is None: view.update(extra_fields=["Vérité ou mensonge 1","Vérité ou mensonge 2","Vérité ou mensonge 3"],extra_write="truth")
            elif d["statements"] is not None:
                view["options"]=d["statements"]
                view["can_vote"]=key in keys and key!=actor
                view["mine"]=room["votes"].get(key)
                if key==actor: view["secret"]="Ton mensonge : "+d["statements"][d["lie"]-1]
            return
        view["options"]=d["statements"] or []
        view["prompt"]="Le mensonge : "+d["statements"][d["lie"]-1] if d["statements"] else "Aucune affirmation envoyée."
        fooled=sum(v!=d["lie"] for k,v in room["votes"].items() if k!=actor)
        for k,row in zip(keys,rows):
            value=room["votes"].get(k)
            gain=2 if k!=actor and value and value==d["lie"] else 2 if k==actor and d["statements"] and fooled>(len(keys)-1)/2 else 0
            row.update(number=value,gain=gain,detail="Auteur" if k==actor else None,score=row["score"]+gain)
        return
    if game=="qui":
        actor=d["actor"]; player=room["players"][actor]["name"]
        view.update(prompt=player+" doit trouver son personnage.",who_questions=d["questions"],who_guesses=d["guesses"],group_actor=key==actor)
        if not reveal:
            if key!=actor and key in keys:
                view["secret"]="Personnage à faire deviner : "+d["character"]
                if d["questions"] and d["questions"][-1]["answer"] is None: view["who_answer"]=True
            elif key==actor:
                pending=bool(d["questions"] and d["questions"][-1]["answer"] is None)
                if len(d["questions"])<8 and not pending: view["who_ask"]=True
                if len(d["guesses"])<8: view["who_guess"]=True
            if key not in keys: view["extra_advance"]="Terminer les questions"
            return
        view["prompt"]="Le personnage était "+d["character"]+"."
        view["who_review"]=key not in keys
        view["who_won"]=d["won"] or d["checked"]
        for k,row in zip(keys,rows):
            gain=3 if k==actor and view["who_won"] else 1 if k!=actor and view["who_won"] else 0
            row.update(gain=gain,detail="Personnage" if k==actor else "Équipe",score=row["score"]+gain)
        return
    if game=="telephone":
        stage=d["stage"]; order=d["ordered"]; count=len(order)
        view.update(prompt="Téléphone dessiné · étape "+str(min(stage+1,4))+" / 4",chain_stage=stage,
                    chain_ready=len(d["entries"]),chain_total=count)
        if not reveal:
            if key in keys:
                index=order.index(key)
                if stage==0: view["secret"]="Dessine : "+d["originals"][key]
                else:
                    previous=d["history"][-1].get(order[(index-1)%count])
                    if stage%2:
                        view.update(drawing=True,strokes=previous or [])
                        if not previous: view["secret"]="Le joueur précédent n’a pas envoyé de dessin."
                    else: view["secret"]="Dessine : "+(previous or "Une étape sans réponse")
                if key not in d["entries"] and now<room["deadline"]:
                    if stage%2: view.update(extra_write="chain_text",extra_fields=["Que représente le dessin ?"])
                    else: view.update(drawing=True,can_draw=True,chain_draw=True)
            if key not in keys and (len(d["entries"])==count or now>=room["deadline"]): view["extra_advance"]="Étape suivante"
            return
        chains=[]; scores=Counter()
        for i,k in enumerate(order):
            stages=[]
            for stage,contributions in enumerate(d["history"]):
                author=order[(i+stage)%count]
                stages.append(dict(name=room["players"][author]["name"],drawing=stage%2==0,value=contributions.get(author)))
            original=d["originals"][k]; final=stages[-1]["value"]
            if final and normalize(final)==normalize(original):
                for stage in range(4): scores[order[(i+stage)%count]]+=1
            chains.append(dict(original=original,stages=stages))
        view["chain_results"]=chains
        for k,row in zip(keys,rows):
            gain=scores[k]; row.update(gain=gain,detail="Chaîne",score=row["score"]+gain)
        return
    if game=="village":
        alive=d["alive"]
        view.update(prompt=("Nuit" if d["stage"]=="night" else "Jour")+" "+str(d["day"])+" · "+d["last"],
                    village_stage=d["stage"],village_day=d["day"])
        if key in keys:
            role=d["roles"][key]
            secret="Ton rôle : "+role+"."
            if role=="Loup": secret+=" Avec "+", ".join(room["players"][k]["name"] for k in keys if k!=key and d["roles"][k]=="Loup") if sum(r=="Loup" for r in d["roles"].values())>1 else " Tu es seul."
            if key in d["visions"]:
                name,wolf=d["visions"][key]; secret+=" Dernière vision : "+name+(" est un loup." if wolf else " n'est pas un loup.")
            if key not in alive: secret+=" Tu es éliminé."
            view["secret"]=secret
        for k,row in zip(keys,rows):
            row["out"]=k not in alive
            # At night, public readiness must not expose the active roles.
            row["ready"]=d["stage"]=="day" and k in d["entries"]
        if not reveal:
            targets=village_targets(d,key) if now<room["deadline"] else []
            view["village_targets"]=[dict(seat=keys.index(k),name=room["players"][k]["name"]) for k in targets] if key not in d["entries"] else []
            required=[k for k in alive if village_targets(d,k)]
            if key not in keys and (all(k in d["entries"] for k in required) or now>=room["deadline"]): view["extra_advance"]="Lever du jour" if d["stage"]=="night" else "Fin du vote"
            return
        view["prompt"]="Victoire : "+d["finished"]
        for k,row in zip(keys,rows):
            won=(d["roles"][k]=="Loup")== (d["finished"]=="Loups")
            gain=3 if won else 0; row.update(gain=gain,detail=d["roles"][k],score=row["score"]+gain)
        return
    view["prompt"]=d["prompt"]
    if not reveal:
        if key in keys and key not in d["entries"]:
            if game=="motcommun": view.update(extra_write="common",extra_fields=["Ton mot"])
            else: view["never_options"]=["Déjà","Jamais","Je passe"]
        return
    if game=="jamais":
        # No individual answer, not even after the round ends.
        counts=Counter(d["entries"].values()); view["never_counts"]=[counts[1],counts[2],counts[3]]
        for row in rows: row.update(gain=0,detail="Réponse privée")
    else:
        counts=Counter(normalize(v) for v in d["entries"].values())
        for k,row in zip(keys,rows):
            word=d["entries"].get(k); gain=min(4,counts[normalize(word)]-1) if word else 0
            row.update(gain=gain,detail=word or "Pas de réponse",score=row["score"]+gain)


ACTIONS={"truth","who_ask","who_answer","who_guess","who_review","extra_advance","chain_draw","chain_text","common","never","village_vote"}


def extra_action(room,view,key,role,action,payload,now):
    if action not in ACTIONS: return None
    game=room["game"]
    if game not in EXTRA_PARTY or not room["turn"]: return 409
    d=room["extra_party"]; keys=list(room["players"]); active=view["phase"]=="vote"
    if action=="truth":
        if game!="verites" or role!="player" or key!=d["actor"] or d["statements"] is not None or not active: return 409
        statements=payload.get("answers"); lie=payload.get("lie")
        if not isinstance(statements,list) or len(statements)!=3 or type(lie) is not int or lie not in (1,2,3): return 400
        clean=[text(s,120) for s in statements]
        if any(s is None for s in clean) or len({normalize(s) for s in clean})!=3: return 400
        d.update(statements=clean,lie=lie); room["votes"][key]=0; room["deadline"]=now+40
    elif action in ("who_ask","who_guess"):
        if game!="qui" or role!="player" or key!=d["actor"] or not active or not view.get(action): return 409
        value=text(payload.get("guess"))
        if value is None: return 400
        if action=="who_ask": d["questions"].append(dict(text=value,answer=None))
        else:
            d["guesses"].append(value)
            if normalize(value)==normalize(d["character"]): d["won"]=True; room["deadline"]=now
    elif action=="who_answer":
        if game!="qui" or role!="player" or not active or not view.get("who_answer") or payload.get("question")!=len(d["questions"]): return 409
        value=payload.get("answer")
        if type(value) is not int or value not in (1,2,3): return 400
        d["questions"][-1]["answer"]=["Oui","Non","Incertain"][value-1]
    elif action=="who_review":
        if game!="qui" or role!="host" or active or not d["guesses"]: return 409
        d["checked"]=not (d["won"] or d["checked"]); d["won"]=False
    elif action=="extra_advance":
        if role!="host" or not active or not view.get("extra_advance"): return 409
        if game=="qui": room["deadline"]=now
        elif game=="telephone" and payload.get("stage")==d["stage"]: chain_advance(room,now)
        elif game=="village" and payload.get("stage")==d["stage"] and payload.get("day")==d["day"]: village_advance(room,now)
        else: return 409
    elif action in ("chain_draw","chain_text"):
        if game!="telephone" or role!="player" or not active or key in d["entries"] or now>=room["deadline"] or payload.get("stage")!=d["stage"]: return 409
        if action=="chain_draw":
            value=payload.get("strokes")
            if d["stage"]%2 or not valid_strokes(value) or len(value)>12 or any(len(s)>50 for s in value): return 400
        else:
            value=text(payload.get("guess"),120)
            if not d["stage"]%2 or value is None: return 400
        d["entries"][key]=value
        if len(d["entries"])==len(keys): chain_advance(room,now)
    elif action in ("common","never"):
        if game!=("motcommun" if action=="common" else "jamais") or role!="player" or key in d["entries"] or not active: return 409
        value=text(payload.get("guess"),35) if action=="common" else payload.get("answer")
        if (action=="common" and (value is None or len(value.split())!=1)) or (action=="never" and (type(value) is not int or value not in (1,2,3))): return 400
        d["entries"][key]=value; room["votes"][key]=1
    elif action=="village_vote":
        if game!="village" or role!="player" or not active or key in d["entries"] or now>=room["deadline"] or payload.get("stage")!=d["stage"] or payload.get("day")!=d["day"]: return 409
        seat=payload.get("seat")
        if type(seat) is not int or not 0<=seat<len(keys) or keys[seat] not in village_targets(d,key): return 400
        d["entries"][key]=keys[seat]
    return 200
