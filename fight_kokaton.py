import os
import random
import sys
import time
import pygame as pg
import math


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書 (キー: (横移動, 縦移動))
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    # 画像の読み込みとサイズ調整 (0度回転、0.9倍に縮小)
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # 元画像が左向きのため、右向きに反転

    # こうかとんが移動する「8方向」に応じた画像を辞書で定義
    imgs = {  
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上 (右向き画像を反時計回りに45度)
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        """
        self.img = __class__.imgs[(+5, 0)] # 初期状態は右向き
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.dire = (+5, 0) # こうかとんの現在の「向き（速度ベクトル）」を保持する変数

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する（やられた時など）
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        """
        sum_mv = [0, 0] # [横方向の合計移動量, 縦方向の合計移動量]
        for k, mv in __class__.delta.items():
            if key_lst[k]: # 押されているキーに対応する移動量を加算
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv) # 実際にこうかとんの位置を移動させる

        if sum_mv != [0, 0]:        # 【難しい点】何もキーを押していない時以外、最新の移動方向を保存
            self.dire = tuple(sum_mv) # リストをタプルに変換してビームの飛ぶ方向に利用する

        if check_bound(self.rct) != (True, True): # 画面外に出てしまったら
            self.rct.move_ip(-sum_mv[0], -sum_mv[1]) # 移動した分を戻す（壁にぶつかって止まる表現）
        
        if not (sum_mv[0] == 0 and sum_mv[1] == 0): # 移動中であれば
            self.img = __class__.imgs[tuple(sum_mv)] # 移動方向に対応した画像に切り替える
        screen.blit(self.img, self.rct)

class Score:
    """
    スコア表示クラス
    """
    def __init__(self):
        # フォントの設定（PCにインストールされているフォントを指定）
        self.fonto = pg.font.SysFont("hgp創英角ﾎﾟｯﾌﾟ体", 30)
        self.color = (0, 0, 255) # 文字の色（青）
        self.score = 0
        # 文字列を画像（Surface）に変換する
        self.img = self.fonto.render(f"スコア：{self.score}", 0, self.color)
        self.rect = self.img.get_rect()
        self.rect.center = (100, 600) # 左下に配置

    def update(self, screen):
        # スコアの数値が変わるため、毎フレーム再描画して画像を更新する
        self.img = self.fonto.render(f"スコア:{self.score}", 0, self.color)
        screen.blit(self.img, self.rect) 

class Explosion:
    """
    爆発に関するクラス
    """
    def __init__(self, bomb):
        """
        爆発エフェクトを生成
        """
        img = pg.image.load("fig/explosion.gif")
        # 元の画像と、上下左右を反転させた画像の2枚をリストに持つ
        self.imgs = [img, pg.transform.flip(img, True, True)]

        self.rct = self.imgs[0].get_rect()
        self.rct.center = bomb.rct.center       # 爆発した爆弾と全く同じ位置に表示
        self.life = 20      # 爆発エフェクトを表示する時間（フレーム数）

    def update(self, screen):
        self.life -= 1 # 1フレームごとに寿命を減らす
        if self.life > 0:
            # 【難しい点】self.life % 2 (2で割った余り) は「1, 0, 1, 0...」と交互に変化する
            # これをインデックスにすることで、通常画像と反転画像が交互に描画され、チカチカするアニメーションになる
            self.img = self.imgs[self.life % 2]
            screen.blit(self.img, self.rct) 
class Beam:
    def __init__(self, bird: "Bird"):
        # 元の画像を base_img として保持しておく（劣化防止のため）
        self.base_img = pg.image.load(f"fig/beam.png")
        self.img = self.base_img
        self.rct = self.img.get_rect()
        
        self.vx, self.vy = bird.dire
        
        # 初期位置の計算（ご提示のコードの通り）
        self.rct.centerx = bird.rct.centerx + bird.rct.width * self.vx / 5
        self.rct.centery = bird.rct.centery + bird.rct.height * self.vy / 5

    def update(self, screen: pg.Surface):

        # 速度ベクトルが変化したので、角度を再計算して画像を回転
        theta = math.atan2(-self.vy, self.vx)
        angle = math.degrees(theta)
        
        # 劣化を防ぐため、必ず base_img から回転させる
        self.img = pg.transform.rotozoom(self.base_img, angle, 1.0)
        self.rct = self.img.get_rect(center=self.rct.center) # 中心を維持してRect更新

        if check_bound(self.rct) == (True, True):
            self.rct.move_ip(self.vx, self.vy)
            screen.blit(self.img, self.rct) 


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))    
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    # bomb = Bomb((255, 0, 0), 10)
    # bombs = []
    # for _ in range(NUM_OF_BOMBS):
    #     bomb = Bomb((255, 0, 0), 10)
    #     bombs.append(bomb)
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]                         
    beam = None  # ゲーム初期化時にはビームは存在しない
    clock = pg.time.Clock()
    tmr = 0
    score=Score()
    beams=[]
    explo = []
    
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                # スペースキー押下でBeamクラスのインスタンス生成
                beams.append(Beam(bird))            
        screen.blit(bg_img, [0, 0])

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)

        for beam in beams:
            beam.update(screen)

        for bomb in bombs:
            bomb.update(screen)

        for ex in explo:
            ex.update(screen)

        beams = [b for b in beams if 0 <= b.rct.right and b.rct.left <= WIDTH and 0 <= b.rct.bottom and b.rct.top <= HEIGHT]
        
        for bomb in bombs:
            if bird.rct.colliderect(bomb.rct):
                fonto = pg.font.Font(None, 80)
                txt = fonto.render("Game Over", True, (255, 0, 0))
                screen.blit(txt, [WIDTH//2-150, HEIGHT//2])
                bird.change_img(8, screen) # やられた顔
                pg.display.update()
                time.sleep(1)
                return
                        
        for j, beam in enumerate(beams):
            for i, bomb in enumerate(bombs):
                if beam is not None and bomb is not None:
                    if beam.rct.colliderect(bomb.rct):
                        explo.append(Explosion(bomb))
                        beams[j] = None  # 当たったビームを消去フラグ
                        bombs[i] = None  # 当たったボムを消去フラグ
                        bird.change_img(6, screen) # こうかとんを喜ぶ顔にする
                        score.score += 1 # スコアアップ
                        pg.display.update()


        # beamsのリストから「Noneではないもの」だけを取り出して新しいリストを作る（これでNoneが削除される）
        beams = [b for b in beams if b is not None]     
        # 画面の右端（WIDTH）より左側にあるビームだけを残す（画面外に出たビームの削除）
 
        # 当たってNoneになった爆弾をリストから完全に除外する
        bombs = [bomb for bomb in bombs if bomb is not None]

        explo = [ex for ex in explo if ex.life > 0]

        # リストにあるすべてのビームの位置を更新して描画

        score.update(screen)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
