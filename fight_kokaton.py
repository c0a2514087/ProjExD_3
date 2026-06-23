import os
import random
import sys
import time
import pygame as pg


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
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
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
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.img = __class__.imgs[tuple(sum_mv)]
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
    """
    こうかとんが放つビームに関するクラス
    """
    def __init__(self, bird:"Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        self.img = pg.image.load(f"fig/beam.png")
        self.rct = self.img.get_rect()
        self.rct.centery = bird.rct.centery #ビームの中心縦座標＝効果トンの中心座標
        self.rct.left = bird.rct.right #ビームの左＝効果トンの右座標
        self.vx, self.vy = +5, 0

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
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

        beams = [b for b in beams if b.rct.right < WIDTH]
        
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
