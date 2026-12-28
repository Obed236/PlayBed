"""Actual responsive puzzle-plus browser smoke tests."""
import os
import threading
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from sandboxed_chromium import launch
from game_chrome_browser_assertions import assert_header, assert_keypad
from app import app
from legacy_identity_fixture import legacy_game_scenarios
_legacy_fixture = legacy_game_scenarios(app)
_legacy_fixture.__enter__()
from puzzle_plus import register_puzzle_plus


def solve_latin(n, givens, signs):
    board=givens[:]
    def choices(i):
        row,col=divmod(i,n)
        result=set(range(1,n+1))-set(board[row*n:(row+1)*n])-set(board[col::n])
        for a,b,sign in signs:
            if a==i and board[b]:
                result={v for v in result if (v<board[b])==(sign=="<")}
            if b==i and board[a]:
                result={v for v in result if (board[a]<v)==(sign=="<")}
        return result
    def search():
        remaining=[i for i,v in enumerate(board) if v==0]
        if not remaining:return True
        i=min(remaining,key=lambda i:len(choices(i)))
        for v in choices(i):
            board[i]=v
            if search():return True
            board[i]=0
        return False
    assert search()
    return board


def solve_pipes(n,masks):
    def rotate(m):return ((m<<1)&15)|(m>>3)
    options=[]
    for mask in masks:
        row={mask}
        for _ in range(3):mask=rotate(mask);row.add(mask)
        options.append(row)
    result=[]
    def connected():
        seen={0};queue=[0]
        while queue:
            i=queue.pop()
            for bit,j in [(1,i-n),(2,i+1),(4,i+n),(8,i-1)]:
                if result[i]&bit and j not in seen:
                    seen.add(j);queue.append(j)
        return len(seen)==n*n
    def search(i):
        if i==n*n:return connected()
        y,x=divmod(i,n)
        for mask in options[i]:
            if y==0 and mask&1 or x==0 and mask&8 or y==n-1 and mask&4 or x==n-1 and mask&2:continue
            if y and bool(mask&1)!=bool(result[i-n]&4):continue
            if x and bool(mask&8)!=bool(result[i-1]&2):continue
            result.append(mask)
            if search(i+1):return True
            result.pop()
        return False
    assert search(0)
    return result


def main():
    if "puzzle_plus_game" not in app.view_functions:
        register_puzzle_plus(app)
    server=make_server("127.0.0.1",0,app,threaded=True)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f"http://127.0.0.1:{server.server_port}/arcade/puzzle-plus/"
    try:
        with sync_playwright() as p:
            browser=launch(p)
            for width in (320,390,800):
                page=browser.new_page(viewport={"width":width,"height":844},has_touch=True,is_mobile=width<500)
                errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                page.add_init_script("let seed=17; Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);")
                def open_game(game):
                    page.goto(base+game)
                    assert_header(page,".plus-header","#plus-reset")
                    if page.locator("#plus-keypad").count():assert_keypad(page,"#plus-keypad")
                    assert page.locator("#plus-board").bounding_box()["width"]<=width
                open_game("tangram")
                for i in range(7):
                    cell=page.locator(".tangram-piece").nth(i);cell.click()
                    while not cell.get_attribute("aria-label").endswith("angle 0 degrés"):
                        page.locator("#plus-extra").click()
                    page.locator(".tangram-target").nth(i).focus()
                    page.keyboard.press("Enter")
                assert page.locator("#plus-overlay").is_visible()
                page.locator("#plus-next").click();assert page.locator(".tangram-piece:not(:disabled)").count()==7
                page.screenshot(path=f"/tmp/plus-tangram-{width}.png")
                open_game("tuyaux")
                def current_mask(cell):
                    label=cell.get_attribute("aria-label")
                    return sum(bit for text,bit in [("haut",1),("droite",2),("bas",4),("gauche",8)] if text in label)
                pipe_cells=page.locator(".pipe-cell")
                masks=[current_mask(pipe_cells.nth(i)) for i in range(16)]
                pipe_cells.nth(1).click();page.locator("#plus-undo").click()
                assert current_mask(pipe_cells.nth(1))==masks[1]
                target=solve_pipes(4,masks)
                for i,mask in enumerate(target):
                    while current_mask(pipe_cells.nth(i))!=mask:pipe_cells.nth(i).click()
                assert page.locator("#plus-overlay").is_visible()
                page.locator("#plus-next").click();assert page.locator(".pipe-cell").count()==25
                page.screenshot(path=f"/tmp/plus-pipes-{width}.png")
                open_game("puzzle")
                page.locator("#plus-extra").click();assert page.locator(".puzzle-board.is-preview").count()==1
                page.locator("#plus-extra").click()
                cells=page.locator(".jigsaw-cell")
                for i in range(9):
                    if cells.nth(i).get_attribute("aria-label").startswith(f"Pièce {i+1},"):continue
                    other=page.locator(f'.jigsaw-cell[aria-label^="Pièce {i+1},"]')
                    cells.nth(i).click();other.click()
                assert page.locator("#plus-overlay").is_visible()
                page.locator("#plus-next").click();assert page.locator(".jigsaw-cell").count()==16
                page.screenshot(path=f"/tmp/plus-jigsaw-{width}.png")
                open_game("futoshiki")
                cells=page.locator(".futo-cell");givens=[int(c.inner_text() or 0) for c in cells.all()]
                children=page.locator("#plus-board > *")
                signs=[]
                for y in range(7):
                    for x in range(7):
                        if (x+y)%2==0:continue
                        sign=children.nth(y*7+x).inner_text()
                        if not sign:continue
                        if x%2: a=y//2*4+(x-1)//2;b=a+1
                        else:a=(y-1)//2*4+x//2;b=a+4
                        signs.append((a,b,sign))
                solution=solve_latin(4,givens,signs)
                for i,v in enumerate(solution):
                    if not givens[i]:
                        cells.nth(i).click();page.locator(f'[data-number="{v}"]').click()
                assert page.locator("#plus-overlay").is_visible()
                page.locator("#plus-next").click();assert page.locator(".futo-cell").count()==25
                page.screenshot(path=f"/tmp/plus-futoshiki-{width}.png")
                open_game("kakuro")
                cells=page.locator(".kak-cell")
                # Mini 1, horizontal sum 8, reached with the second cell still empty.
                cells.nth(0).click();page.locator('[data-number="8"]').click()
                assert "is-conflict" in (cells.nth(0).get_attribute("class") or "").split()
                assert not page.locator("#plus-overlay").is_visible()
                page.locator("#plus-undo").click()
                assert "is-conflict" not in (cells.nth(0).get_attribute("class") or "").split()
                assert not cells.nth(0).inner_text()
                for i,v in enumerate([7,1,8,3]):cells.nth(i).click();page.locator(f'[data-number="{v}"]').click()
                assert page.locator("#plus-overlay").is_visible()
                page.locator("#plus-level").select_option("3");assert page.locator(".kak-cell").count()==17
                page.screenshot(path=f"/tmp/plus-kakuro-{width}.png")
                open_game("ponts")
                # First fixed puzzle solution, verified independently by the logic test.
                nodes=[(0,0),(2,0),(4,0),(0,2),(4,2),(0,4),(2,4),(4,4)]
                edges=[]
                for i,(x,y) in enumerate(nodes):
                    for j,(u,v) in enumerate(nodes[i+1:],i+1):
                        if x==u and not any(px==x and min(y,v)<py<max(y,v) for px,py in nodes):edges.append((i,j))
                        elif y==v and not any(py==y and min(x,u)<px<max(x,u) for px,py in nodes):edges.append((i,j))
                for (a,b),v in zip(edges,[1,2,1,0,2,1,1,2,1,2]):
                    for _ in range(v):
                        for i in (a,b):
                            page.locator(".pont-island").nth(i).focus();page.keyboard.press("Enter")
                assert page.locator("#plus-overlay").is_visible()
                page.locator("#plus-next").click();assert page.locator(".pont-island").count()==11
                page.screenshot(path=f"/tmp/plus-ponts-{width}.png")
                assert not errors,errors
                page.close()
            browser.close()
    finally:server.shutdown();thread.join()
    print("All six puzzle-plus games solved through browser controls at 320, 390 and 800 pixels.")


if __name__=="__main__":main()
