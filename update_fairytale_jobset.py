#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Update only compatible normal battle strategy (61-149) in existing jobset.
Run from repository root. Dry run by default; --apply writes an atomic replacement.
The uploaded 2026-12-10 source is embedded; no additional JSON is required.
"""
import argparse
import copy
import datetime
import json
import re
import sys
from pathlib import Path

SOURCE = json.loads(r'''{"slots":{"1":"超级机枪射手","2":"原始豌豆射手","3":"凤凰木花车","4":"能量花","5":"地锯草","6":"三叶草","7":"魔音甜菜","8":"飓风甘蓝"},"slotModes":{"artifactswipe":"once","card1":"once","card2":"once","card3":"once","card4":"once","card5":"once","card6":"end","card7":"end","card8":"end","feed":"once","shovel":"once","skill":"once","tapcell":"once"},"slotOrder":[{"key":"card1","from":-1,"to":-1,"picked":[0,1,2,3,4,5,6,7,8,9]},{"key":"card2","from":-1,"to":-1,"picked":[11,12]},{"key":"card2","from":-1,"to":-1,"picked":[14,15]},{"key":"card2","from":5,"to":6},{"key":"card2","from":13,"to":14},{"key":"ga:wave","ga":"wave"},{"key":"ga:speed","ga":"speed"},{"key":"card4","from":1,"to":2},{"key":"card4","from":0,"to":1},{"key":"ga:bean","ga":"bean"},{"key":"ga:bean","ga":"bean"},{"key":"ga:bean","ga":"bean"},{"key":"ga:bean","ga":"bean"},{"key":"card2","from":9,"to":10},{"key":"card2","from":-1,"to":-1,"picked":[2,3,4]},{"key":"card2","from":6,"to":7},{"key":"card2","from":10,"to":11},{"key":"card2","from":-1,"to":-1,"picked":[7,8]},{"key":"card3","from":0,"to":1},{"key":"card2","from":-1,"to":-1,"picked":[0,1]},{"key":"card2","from":-1,"to":-1,"picked":[16,17,18,19]},{"key":"ga:artifact","ga":"artifact","artName":"葫芦神器","artType":"special","artBody":"big"},{"key":"card2","from":20,"to":21},{"key":"shovel","from":0,"to":1},{"key":"card3","from":-1,"to":-1,"picked":[1,2]},{"key":"ga:wait","ga":"wait","ms":2000},{"key":"card5","from":0,"to":1},{"key":"ga:wait","ga":"wait","ms":5000},{"key":"feed","from":0,"to":1},{"key":"card2","from":-1,"to":-1,"picked":[21,22,23]}],"loopOrder":[],"endOrder":[{"key":"shovel","from":0,"to":1},{"key":"ga:speed","ga":"speed"},{"key":"ga:wait","ga":"wait","ms":500},{"key":"card7","from":0,"to":1},{"key":"ga:wait","ga":"wait","ms":500},{"key":"card8","from":-1,"to":-1,"picked":[0,1]},{"key":"ga:wait","ga":"wait","ms":2000},{"key":"card6","from":0,"to":1},{"key":"ga:artifact","ga":"artifact","artName":"葫芦神器","artType":"special","artBody":"big"},{"key":"ga:wait","ga":"wait","ms":5000}],"waitAfter":{},"boardEarly":[[[{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":18,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":1,"seq":1,"type":"plant"},{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":57,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":1,"seq":14,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":1,"row":1,"seq":1,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":72}],[{"col":2,"id":"card3","label":"凤凰木花车","mode":"once","ord":11,"plant":{"img":"static/plant/phoenixfloat.webp","name":"凤凰木花车","rare":4},"row":1,"seq":5,"type":"plant"}],[{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":49,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":1,"seq":12,"type":"plant"},{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":58,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":1,"seq":15,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":3,"row":1,"seq":6,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":77}],[],[],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":6,"row":1,"seq":19,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":62}],[],[],[]],[[{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":19,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":2,"seq":2,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":1,"row":2,"seq":2,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":73}],[],[{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":33,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":2,"seq":9,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":3,"row":2,"seq":7,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":78}],[{"col":4,"id":"card6","label":"三叶草","mode":"end","ord":56,"plant":{"img":"static/plant/blover.webp","name":"三叶草","rare":2},"row":2,"seq":1,"type":"plant"},{"id":"card4","label":"能量花","type":"plant","mode":"once","col":4,"row":2,"seq":2,"plant":{"name":"能量花","img":"static/plant/powerlily.webp","rare":2},"ord":67}],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":5,"row":2,"seq":24,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":69}],[],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":7,"row":2,"seq":20,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":63}],[{"col":8,"id":"card8","label":"飓风甘蓝","mode":"end","ord":37,"plant":{"img":"static/plant/hurrikale.webp","name":"飓风甘蓝","rare":2},"row":2,"seq":1,"type":"plant"}],[]],[[{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":20,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":3,"seq":3,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":1,"row":3,"seq":3,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":74}],[],[{"col":3,"id":"card3","label":"凤凰木花车","mode":"once","ord":10,"plant":{"img":"static/plant/phoenixfloat.webp","name":"凤凰木花车","rare":4},"row":3,"seq":4,"type":"plant"}],[{"col":4,"id":"card2","label":"原始豌豆射手","mode":"once","ord":34,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":3,"seq":10,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":4,"row":3,"seq":8,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":79}],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":5,"row":3,"seq":25,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":70}],[],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":7,"row":3,"seq":21,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":64}],[{"col":8,"id":"card5","label":"地锯草","mode":"once","ord":45,"plant":{"img":"static/plant/gardenergrass.webp","name":"地锯草","rare":4},"row":3,"seq":1,"type":"plant"},{"id":"feed","label":"喂豆","type":"feed","mode":"once","col":8,"row":3,"seq":1,"ord":68}],[{"col":9,"id":"shovel","label":"铲子","mode":"once","ord":42,"row":3,"seq":1,"type":"shovel"},{"col":9,"id":"card7","label":"魔音甜菜","mode":"end","ord":43,"plant":{"img":"static/plant/phatbeet.webp","name":"魔音甜菜","rare":2},"row":3,"seq":1,"type":"plant"},{"col":9,"id":"shovel","label":"铲子","mode":"end","ord":44,"row":3,"seq":1,"type":"shovel"}]],[[{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":21,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":4,"seq":4,"type":"plant"},{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":60,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":4,"seq":17,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":1,"row":4,"seq":4,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":75}],[],[{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":24,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":4,"seq":7,"type":"plant"},{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":35,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":4,"seq":11,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":3,"row":4,"seq":9,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":80}],[{"col":4,"id":"card4","label":"能量花","mode":"once","ord":55,"plant":{"img":"static/plant/powerlily.webp","name":"能量花","rare":2},"row":4,"seq":1,"type":"plant"}],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":5,"row":4,"seq":26,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":71}],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":6,"row":4,"seq":22,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":65}],[],[{"col":8,"id":"card8","label":"飓风甘蓝","mode":"end","ord":38,"plant":{"img":"static/plant/hurrikale.webp","name":"飓风甘蓝","rare":2},"row":4,"seq":2,"type":"plant"}],[]],[[{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":22,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":5,"seq":5,"type":"plant"},{"col":1,"id":"card2","label":"原始豌豆射手","mode":"once","ord":61,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":5,"seq":18,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":1,"row":5,"seq":5,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":76}],[{"col":2,"id":"card3","label":"凤凰木花车","mode":"once","ord":7,"plant":{"img":"static/plant/phoenixfloat.webp","name":"凤凰木花车","rare":4},"row":5,"seq":1,"type":"plant"}],[{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":50,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":5,"seq":13,"type":"plant"},{"col":3,"id":"card2","label":"原始豌豆射手","mode":"once","ord":59,"plant":{"img":"static/plant/primalpeashooter.webp","name":"原始豌豆射手","rare":2},"row":5,"seq":16,"type":"plant"},{"id":"card1","label":"超级机枪射手","type":"plant","mode":"once","col":3,"row":5,"seq":10,"plant":{"name":"超级机枪射手","img":"static/plant/megagatling.webp","rare":4},"ord":81}],[],[],[{"id":"card2","label":"原始豌豆射手","type":"plant","mode":"once","col":6,"row":5,"seq":23,"plant":{"name":"原始豌豆射手","img":"static/plant/primalpeashooter.webp","rare":2},"ord":66}],[],[],[]]],"non_boss":{"plant":[{"slot":"1","cells":["格子1_1","格子3_1","格子1_2","格子3_2","格子1_3","格子4_3","格子1_4","格子3_4","格子1_5","格子3_5"]},{"slot":"2","cells":["格子1_1","格子1_1","格子3_1","格子3_1","格子6_1","格子1_2","格子3_2","格子5_2","格子7_2","格子1_3","格子4_3","格子5_3","格子7_3","格子1_4","格子1_4","格子3_4","格子3_4","格子5_4","格子6_4","格子1_5","格子1_5","格子3_5","格子3_5","格子6_5"]},{"slot":"3","cells":["格子2_1","格子3_3","格子2_5"]},{"slot":"4","cells":["格子4_2","格子4_4"]},{"slot":"5","cells":["格子8_3"]},{"slot":"6","cells":["格子4_2"]},{"slot":"7","cells":["格子9_3"]},{"slot":"8","cells":["格子8_2","格子8_4"]}],"feed":["格子8_3"],"shovel":["格子9_3","格子9_3"],"wave":false,"auto_wave":null,"zombie_speed":null,"once_chain":[{"key":"card1","slot":1,"type":"plant","label":"超级机枪射手","mode":"once","cells":["格子1_1","格子1_2","格子1_3","格子1_4","格子1_5","格子3_1","格子3_2","格子4_3","格子3_4","格子3_5"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子1_1","格子3_1"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子1_4","格子1_5"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子3_4"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子3_5"]},{"key":"ga:wave","slot":null,"type":"action","action":"wave","label":"点波","mode":"once","cells":[]},{"key":"ga:speed","slot":null,"type":"action","action":"speed","label":"加速","mode":"once","cells":[]},{"key":"card4","slot":4,"type":"plant","label":"能量花","mode":"once","cells":["格子4_2"]},{"key":"card4","slot":4,"type":"plant","label":"能量花","mode":"once","cells":["格子4_4"]},{"key":"ga:bean","slot":null,"type":"action","action":"bean","label":"捡豆","mode":"once","cells":[]},{"key":"ga:bean","slot":null,"type":"action","action":"bean","label":"捡豆","mode":"once","cells":[]},{"key":"ga:bean","slot":null,"type":"action","action":"bean","label":"捡豆","mode":"once","cells":[]},{"key":"ga:bean","slot":null,"type":"action","action":"bean","label":"捡豆","mode":"once","cells":[]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子3_1"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子1_3","格子1_4","格子1_5"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子3_2"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子3_5"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子4_3","格子3_4"]},{"key":"card3","slot":3,"type":"plant","label":"凤凰木花车","mode":"once","cells":["格子2_5"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子1_1","格子1_2"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子6_1","格子7_2","格子7_3","格子6_4"]},{"key":"ga:artifact","slot":null,"type":"action","action":"artifact","label":"使用神器","mode":"once","cells":[],"artName":"葫芦神器","artType":"special","artBody":"big"},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子6_5"]},{"key":"shovel","slot":null,"type":"shovel","label":"铲子","mode":"once","cells":["格子9_3"]},{"key":"card3","slot":3,"type":"plant","label":"凤凰木花车","mode":"once","cells":["格子3_3","格子2_1"]},{"key":"ga:wait","slot":null,"type":"action","action":"wait","label":"等待","mode":"once","cells":[],"ms":2000},{"key":"card5","slot":5,"type":"plant","label":"地锯草","mode":"once","cells":["格子8_3"]},{"key":"ga:wait","slot":null,"type":"action","action":"wait","label":"等待","mode":"once","cells":[],"ms":5000},{"key":"feed","slot":null,"type":"feed","label":"喂豆","mode":"once","cells":["格子8_3"]},{"key":"card2","slot":2,"type":"plant","label":"原始豌豆射手","mode":"once","cells":["格子5_2","格子5_3","格子5_4"]}],"loop_chain":[],"end_chain":[{"key":"shovel","slot":null,"type":"shovel","label":"铲子","mode":"end","cells":["格子9_3"]},{"key":"ga:speed","slot":null,"type":"action","action":"speed","label":"加速","mode":"end","cells":[]},{"key":"ga:wait","slot":null,"type":"action","action":"wait","label":"等待","mode":"end","cells":[],"ms":500},{"key":"card7","slot":7,"type":"plant","label":"魔音甜菜","mode":"end","cells":["格子9_3"]},{"key":"ga:wait","slot":null,"type":"action","action":"wait","label":"等待","mode":"end","cells":[],"ms":500},{"key":"card8","slot":8,"type":"plant","label":"飓风甘蓝","mode":"end","cells":["格子8_2","格子8_4"]},{"key":"ga:wait","slot":null,"type":"action","action":"wait","label":"等待","mode":"end","cells":[],"ms":2000},{"key":"card6","slot":6,"type":"plant","label":"三叶草","mode":"end","cells":["格子4_2"]},{"key":"ga:artifact","slot":null,"type":"action","action":"artifact","label":"使用神器","mode":"end","cells":[],"artName":"葫芦神器","artType":"special","artBody":"big"},{"key":"ga:wait","slot":null,"type":"action","action":"wait","label":"等待","mode":"end","cells":[],"ms":5000}],"sequence":[{"slot":1,"order":1,"type":"plant","label":"超级机枪射手","cell":"格子1_1","mode":"once"},{"slot":1,"order":2,"type":"plant","label":"超级机枪射手","cell":"格子1_2","mode":"once"},{"slot":1,"order":3,"type":"plant","label":"超级机枪射手","cell":"格子1_3","mode":"once"},{"slot":1,"order":4,"type":"plant","label":"超级机枪射手","cell":"格子1_4","mode":"once"},{"slot":1,"order":5,"type":"plant","label":"超级机枪射手","cell":"格子1_5","mode":"once"},{"slot":1,"order":6,"type":"plant","label":"超级机枪射手","cell":"格子3_1","mode":"once"},{"slot":1,"order":7,"type":"plant","label":"超级机枪射手","cell":"格子3_2","mode":"once"},{"slot":1,"order":8,"type":"plant","label":"超级机枪射手","cell":"格子4_3","mode":"once"},{"slot":1,"order":9,"type":"plant","label":"超级机枪射手","cell":"格子3_4","mode":"once"},{"slot":1,"order":10,"type":"plant","label":"超级机枪射手","cell":"格子3_5","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子1_1","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子3_1","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子1_4","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子1_5","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子3_4","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子3_5","mode":"once"},{"slot":4,"order":1,"type":"plant","label":"能量花","cell":"格子4_2","mode":"once"},{"slot":4,"order":1,"type":"plant","label":"能量花","cell":"格子4_4","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子3_1","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子1_3","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子1_4","mode":"once"},{"slot":2,"order":3,"type":"plant","label":"原始豌豆射手","cell":"格子1_5","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子3_2","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子3_5","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子4_3","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子3_4","mode":"once"},{"slot":3,"order":1,"type":"plant","label":"凤凰木花车","cell":"格子2_5","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子1_1","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子1_2","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子6_1","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子7_2","mode":"once"},{"slot":2,"order":3,"type":"plant","label":"原始豌豆射手","cell":"格子7_3","mode":"once"},{"slot":2,"order":4,"type":"plant","label":"原始豌豆射手","cell":"格子6_4","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子6_5","mode":"once"},{"slot":null,"order":1,"type":"shovel","label":"铲子","cell":"格子9_3","mode":"once"},{"slot":3,"order":1,"type":"plant","label":"凤凰木花车","cell":"格子3_3","mode":"once"},{"slot":3,"order":2,"type":"plant","label":"凤凰木花车","cell":"格子2_1","mode":"once"},{"slot":5,"order":1,"type":"plant","label":"地锯草","cell":"格子8_3","mode":"once"},{"slot":null,"order":1,"type":"feed","label":"喂豆","cell":"格子8_3","mode":"once"},{"slot":2,"order":1,"type":"plant","label":"原始豌豆射手","cell":"格子5_2","mode":"once"},{"slot":2,"order":2,"type":"plant","label":"原始豌豆射手","cell":"格子5_3","mode":"once"},{"slot":2,"order":3,"type":"plant","label":"原始豌豆射手","cell":"格子5_4","mode":"once"}]},"endType":"detect","endPostDelay":20000,"endLoopCount":3,"endAfterAction":"restart","endSettleMs":8000,"endSubAction":"end"}''')

DEFAULT = Path("assets/resource/jobs/pvz_20261210_090646_squad.json")
DETECT = "无尽挑战_收尾"
END = "无尽挑战_组合动作_收尾"


def fast_combo(chain):
    keys = [s.get("key") for s in chain]
    hits = [i for i in range(len(keys)-2)
            if keys[i:i+3] == ["card7", "ga:wait", "card8"]]
    if len(hits) != 1:
        raise ValueError("Unexpected magic/cabbage action order")
    i = hits[0]
    for seg in (chain[i], chain[i+2]):
        seg["noint"] = True
        seg.pop("waits", None)
        seg.pop("comboMs", None)
    del chain[i+1]


def prepare(old, author_restart=False, author_timing=False):
    job = copy.deepcopy(old)
    src = copy.deepcopy(SOURCE)
    if job.get("world") != "童话世界":
        raise ValueError("Target is not the Fairy Tale jobset")
    hits = [t for t in job["tables"] if (t["from_level"], t["to_level"]) == (61, 150)]
    if len(hits) != 1:
        raise ValueError("Expected exactly one 61-149 table")
    t = hits[0]
    if t["slots"] != src["slots"]:
        raise ValueError("Normal slot names differ; refusing to overwrite")
    if t.get("compiled", {}).get("v") != 3 or not t["compiled"].get("normal"):
        raise ValueError("Expected existing compiled v3 normal strategy")
    if not author_timing:
        fast_combo(src["non_boss"]["end_chain"])
        fast_combo(src["endOrder"])
    # Preserve user's pre-battle options rather than re-enabling iOS-incompatible toggles.
    for k in ("auto_wave", "zombie_speed", "wave"):
        if k in t["non_boss"]:
            src["non_boss"][k] = copy.deepcopy(t["non_boss"][k])
    for k in ("slotModes", "slotOrder", "loopOrder", "endOrder", "waitAfter", "boardEarly", "non_boss"):
        t[k] = copy.deepcopy(src[k])
    # Keep existing last-wave trigger and post-failure/retry policy by default.
    if author_restart:
        # These settings are shared with BOSS unless an explicit boss override is set.
        for key, bosskey in (("endAfterAction", "bossEndAfterAction"),
                             ("endSubAction", "bossEndSubAction"),
                             ("endSettleMs", "bossEndSettleMs")):
            if t.get(bosskey) is None:
                t[bosskey] = t.get(key)
            t[key] = src[key]
    return job, t


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=DEFAULT)
    parser.add_argument("--apply", action="store_true", help="Write after validation")
    parser.add_argument("--author-restart", action="store_true", help="Adopt author normal restart policy")
    parser.add_argument("--author-timing", action="store_true", help="Keep author's 500ms magic-to-cabbage wait instead of noint")
    args = parser.parse_args()
    p = args.target.resolve()
    if not (Path("agent/jobset/compile.py").is_file()):
        raise SystemExit("Run this script from MAAPVZ repository root")
    old = json.loads(p.read_text(encoding="utf-8-sig"))
    job, t = prepare(old, args.author_restart, args.author_timing)
    sys.path.insert(0, str(Path("agent").resolve()))
    from jobset.compile import compile_jobset
    rebuilt = compile_jobset(job)
    compiled_t = next(x for x in rebuilt["tables"] if x["from_level"] == 61 and x["to_level"] == 150)
    normal = compiled_t["compiled"]["normal"]
    if not normal[DETECT].get("enabled"):
        raise ValueError("Recompiled last-wave detector is not enabled")
    dsl = normal[END]["custom_action_param"]
    if not args.author_timing:
        groups = re.findall(r"「([^」]+)」", dsl)
        if not any(len(g.split(";")) == 3 and all(a.startswith("swipe:") for a in g.split(";")) for g in groups):
            raise ValueError("Compiler did not emit a three-swipe no-interval group; nothing written")
    t["compiled"]["normal"] = normal
    old_t = next(x for x in old["tables"] if x["from_level"] == 61)
    for key in ("squad", "boss_squad", "squadEnabled", "lineup", "boss_lineup", "slots", "bossSlots", "boss", "boardLate", "fail_after"):
        assert t.get(key) == old_t.get(key), key
    assert t["compiled"]["boss"] == old_t["compiled"]["boss"]
    assert job["outer_pick"] == old["outer_pick"] and job["code"] == old["code"]
    assert all(a == b for a,b in zip(job["tables"],old["tables"]) if a["from_level"] != 61)
    print("Target:", p)
    print("Scope: normal 61-149 only; squads, boss, outer_pick, other tables unchanged")
    print("Last-wave delay:", normal[DETECT].get("post_delay"), "ms")
    print("After end:", t.get("endAfterAction"), t.get("endSubAction"))
    print("End DSL:", dsl)
    if not args.apply:
        print("PREVIEW ONLY. Add --apply to write.")
        return
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = p.with_name(p.name + "." + stamp + ".bak")
    backup.write_bytes(p.read_bytes())
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json.loads(tmp.read_text(encoding="utf-8"))
    tmp.replace(p)
    print("UPDATED:", p)
    print("BACKUP:", backup)

if __name__ == "__main__":
    main()
