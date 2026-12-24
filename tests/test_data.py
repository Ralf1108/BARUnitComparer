"""Tests of the website's data: the rules of exporter/unit_rules.py (docs/website.md) and the files in website/assets/ that the page reads.

    python -m unittest discover -s tests -v

Needs no game installation (the icons are not made here). The environment variable BARUNIT_ASSETS: another assets folder (a test of the exporter, or the chain of tests/make_chain_site.py).
Run by the workflow .github/workflows/tests.yml (before the site is published, and for every pull request); the chain tests are in test_chain.py, the helpers in test_tools.py.
"""
import gzip, json, os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(os.environ.get('BARUNIT_ASSETS') or ROOT / 'website' / 'assets')
sys.path.insert(0, str(ROOT / 'exporter'))
sys.path.insert(0, str(ROOT / 'shared'))
import unit_rules as ru  # noqa: E402   (category, dps, texts, reduce_unit, natural)
import reduce_units  # noqa: E402   (the chain: compare)
import bar_common  # noqa: E402

FIELDS = {'name', 'description', 'faction', 'category', 'tech', 'metal', 'energy', 'buildTime', 'buildPower', 'energyMake', 'hitpoints', 'radar', 'speed', 'weapons', 'shotDamage', 'shotsPerSecond', 'dps', 'airDps', 'range', 'aoe', 'weaponList', 'turnRate', 'acceleration', 'edge', 'inaccuracy', 'moveError', 'velocity', 'selfDDamage', 'deathDamage'}
CATEGORIES = {'bots', 'vehicles', 'air', 'sea', 'hover', 'factories', 'defense', 'buildings'}


def weapon(**kw):
    return {'type': 'BeamLaser', 'reload': 1.0, 'damages': {'default': 100}, **kw}


class Rules(unittest.TestCase):
    def test_category(self):
        self.assertEqual(ru.category({'isFactory': True}, {'group': 'bot'}), 'factories')
        self.assertEqual(ru.category({}, {'group': 'buildings', 'filler': True}), 'defense')
        self.assertEqual(ru.category({}, {'group': 'turrets'}), 'defense')
        self.assertEqual(ru.category({}, {'group': 'ships'}), 'sea')
        self.assertEqual(ru.category({'isImmobile': True}, {'group': 'vehicle', 'weapons': [weapon()]}), 'defense')   # leghive stands still, its group is that of its drones
        self.assertEqual(ru.category({}, {'group': 'buildings'}), 'buildings')

    def test_dps(self):
        self.assertAlmostEqual(ru.dps([weapon(projectiles=2, salvoSize=3, reload=2.0)]), 300)
        self.assertAlmostEqual(ru.dps([weapon(damages={'default': 10, 'vtol': 50})]), 50)   # the larger of ground and air
        for left_out in ({'paralyzer': True}, {'stockpile': True}, {'manualFire': True}, {'interceptor': 1}, {'isShield': True}, {'customParams': {'bogus': 1}}):
            self.assertEqual(ru.dps([weapon(**left_out)]), 0, left_out)
        self.assertEqual(ru.dps([weapon(reload=0)]), 0)

    def test_shots(self):
        shot, rate = ru.shots([weapon(projectiles=2, salvoSize=3, reload=2.0)])
        self.assertEqual((shot, rate), (600, 0.5))   # one shot: all projectiles of the salvo; 1 / reload
        shot, rate = ru.shots([weapon(reload=1.0), weapon(reload=0.5)])   # two weapons: 100 + 100 per shot, 100 + 200 per second
        self.assertEqual(shot, 200)
        self.assertAlmostEqual(shot * rate, ru.dps([weapon(reload=1.0), weapon(reload=0.5)]))   # damage per shot times shots per second is the DPS
        self.assertEqual(ru.shots([weapon(paralyzer=True)]), (0, 0))

    def test_air(self):
        self.assertTrue(ru.hits_air(weapon(onlyTargets=['notsub'])))   # every aircraft is notsub
        self.assertTrue(ru.hits_air(weapon()))   # no targets named (an export without them): every unit
        self.assertFalse(ru.hits_air(weapon(onlyTargets=['surface'])))
        self.assertFalse(ru.hits_air(weapon(type='AircraftBomb', onlyTargets=['notsub'])))   # a bomb falls
        self.assertEqual([ru.targets(weapon(onlyTargets=t)) for t in (['vtol'], ['notsub'], ['surface'], ['t4air', 'vtol'])], ['air', 'both', 'ground', 'air'])
        ws = [weapon(damages={'default': 100, 'vtol': 20}, onlyTargets=['notsub']), weapon(damages={'default': 50, 'vtol': 50}, onlyTargets=['surface'], damageAreaOfEffect=48)]
        self.assertEqual((ru.air_dps(ws), ru.area(ws)), (20, 96))   # the area of effect as the diameter (the engine has the radius)

    def test_blast(self):
        self.assertEqual(ru.blast({'damages': {'default': 2700.0, 'vtol': 5}}), 2700)   # the damage against the default armour
        self.assertEqual(ru.blast(None), 0)   # an export without the explosions

    def test_aim(self):
        w = weapon(edgeEffectiveness=0.15, accuracy=0.041825, sprayAngle=0, targetMoveError=0.1, projectilespeed=18.333334, damageAreaOfEffect=37.5)
        self.assertEqual(ru.aim(w), {'edge': 0.15, 'inaccuracy': 2.4, 'moveError': 0.1, 'velocity': 550})   # radians to degrees, elmos per frame to per second
        self.assertEqual(ru.diameter(w), 75)   # a radius of 37.5: 75, not 76 (the radius rounded first)
        strong, weak = weapon(reload=0.5, edgeEffectiveness=1), weapon(reload=2.0, edgeEffectiveness=0.5)
        self.assertIs(ru.main_weapon([weak, strong]), strong)   # the weapon with the most DPS stands for the unit
        self.assertIsNone(ru.main_weapon([weapon(paralyzer=True)]))

    def test_weapon_list(self):
        ws = [weapon(name='corcom_laser', description='J7Laser', reload=0.5, onlyTargets=['notsub']), weapon(name='corcom_dgun', description='Disintegrator', type='DGun', manualFire=True),
              weapon(name='corcom_kick', customParams={'bogus': 1}), weapon(name='corcom_aim', damages={'default': 0}), weapon(name='corcom_gate', type='Shield', isShield=True),
              weapon(name='corcom_bats', description='Plasma', projectiles=2), weapon(name='corcom_bats', description='Plasma', projectiles=2)]
        got = ru.weapon_list('corcom', ws)
        self.assertEqual([w['id'] for w in got], ['laser', 'dgun', 'bats'])   # no bogus weapon, none without damage, no shield; the unit's name taken off
        self.assertEqual({k: got[0][k] for k in ('name', 'type', 'shotDamage', 'shotsPerSecond', 'dps')}, {'name': 'J7Laser', 'type': 'BeamLaser', 'shotDamage': 100, 'shotsPerSecond': 2, 'dps': 200})
        self.assertEqual(got[1]['kind'], 'dgun')   # left out of the totals, marked in the list
        self.assertEqual((got[2]['n'], got[2]['shotDamage'], got[2]['dps']), (2, 400, 400))   # mounted twice: one entry, both mounts counted
        self.assertEqual([w['id'] for w in ru.weapon_list('corcom_scav', [weapon(name='corcom_scav_laser')])], ['laser'])   # the same id in the Scavenger copy

    def test_high_trajectory(self):
        low, high = weapon(name='armguard_plasma', description='Plasma'), weapon(name='armguard_plasma_high', description='Plasma')
        self.assertEqual(ru.dps([low, high]), 100)   # only one of the two trajectories fires: counted once
        self.assertEqual([w.get('kind') for w in ru.weapon_list('armguard', [low, high])], [None, 'high'])   # both in the list, the high one marked
        a, b = weapon(name='armvang_shocker_low', description='Shock'), weapon(name='armvang_shocker_high', description='Shock')
        self.assertEqual(ru.dps([a, b]), 100)
        top, bottom = weapon(name='corhllt_hllt_top', description='Laser'), weapon(name='corhllt_hllt_bottom', description='Laser')
        self.assertEqual(ru.dps([top, bottom]), 200)   # two lasers that fire together: both counted

    def test_texts(self):
        self.assertEqual(ru.texts('armx', {'humanName': 'Pawn', 'description': 'Fast bot'}), ('Pawn', 'Fast bot'))
        self.assertEqual(ru.texts('armprowl', {'humanName': 'units.names.armprowl', 'description': 'Prowler'}), ('Prowler', ''))
        self.assertEqual(ru.texts('armx', {'humanName': 'units.names.armx', 'description': 'units.descriptions.armx'}), ('armx', ''))
        self.assertEqual(ru.texts('armx', {'humanName': 'Pawn', 'description': 'units.descriptions.armx'}), ('Pawn', ''))
        self.assertEqual(ru.texts('armprowl_scav', {'humanName': 'Scavenger units.names.armprowl', 'description': 'Prowler'}), ('Scavenger Prowler', ''))
        self.assertEqual(ru.texts('armx_scav', {'humanName': 'Scavenger units.names.armx', 'description': 'units.descriptions.armx'}), ('armx_scav', ''))

    def test_build_time(self):
        self.assertEqual([ru.build_time(v) for v in (1650.0, None, -2147483648)], [1650, 0, 0])   # an overflow of the engine is unknown

    def test_rate_keeps_its_places(self):
        nuke = ru.weapon_list('armsilo', [weapon(name='armsilo_nuke', reload=30, stockpile=True)])[0]
        self.assertAlmostEqual(1 / nuke['shotsPerSecond'], 30, places=2)   # not 1 / 0.03 = 33.3

    def test_reduce_unit(self):
        unit = {'game': {'metalCost': 50, 'energyCost': 900, 'buildTime': 1500, 'health': 370, 'speed': 81.3, 'energyMake': 5, 'energyUpkeep': 1, 'windGenerator': 2, 'maxWeaponRange': 180},
                'editor': {'faction': 'arm', 'group': 'bot', 'tech': 1, 'humanName': 'Pawn', 'description': 'Fast bot', 'weapons': [weapon(), weapon(customParams={'bogus': 1}, type='Cannon')]}}
        r = ru.reduce_unit('armpw', unit)
        self.assertEqual(set(r), FIELDS)
        self.assertEqual((r['category'], r['buildTime'], r['energyMake'], r['weapons'], r['dps']), ('bots', 1500, 6, ['BeamLaser'], 100))   # the build time raw, as in the game file

    def test_compare_with_version_before(self):
        base = {'a': {'metal': 1, 'icon': 'x.png'}, 'b': {'metal': 1}, 'lootboxnano_t1': {'metal': 1}, 'gone': {'metal': 1}}
        units = {'a': {'metal': 2, 'icon': 'y.png'}, 'b': {'metal': 1}, 'c': {'metal': 2}, 'lootboxnano_t1': {'metal': 2}, 'new': {'metal': 1}}
        base['c'] = {'metal': 1}
        changed, pictures = reduce_units.compare(units, {'a': '1', 'b': '2', 'c': '2', 'lootboxnano_t1': '2'}, base, {'a': '1', 'b': '1', 'c': '1', 'lootboxnano_t1': '1'})
        # a: only a value; b: only a picture = no change; c: both; the loot boxes get a model by chance: their picture is no change
        self.assertEqual((changed, pictures), ({'a', 'c', 'lootboxnano_t1', 'new'}, {'c', 'new'}))
        self.assertEqual(reduce_units.compare({'b': {'metal': 1}}, {}, {'b': {'metal': 1}}, {'b': '1'}), (set(), set()))   # without fingerprints only the values count

    def test_shared_rules(self):
        self.assertEqual([bar_common.faction_of(u) for u in ('armpw', 'corak_scav', 'raptor_land_x', 'legcom')], ['arm', 'scv', 'rap', 'leg'])
        self.assertEqual(bar_common.version_name('Beyond All Reason test-1 a/b'), 'test-1_a_b')


class Assets(unittest.TestCase):
    """The files the page reads (website/assets/): versions.json, the reduced file of the base version, the diff files of the later ones (each against the version
    before it), counterparts.json, counters.json."""
    @classmethod
    def setUpClass(cls):
        listing = json.loads((ASSETS / 'versions.json').read_text(encoding='utf-8'))
        cls.versions, cls.checked = listing['versions'], listing.get('checkedUpTo', '')
        cls.data = {}
        for v in cls.versions:
            with gzip.open(ASSETS / v['dir'] / 'data' / v['file'], 'rt', encoding='utf-8') as f:
                cls.data[v['dir']] = json.load(f)
        cls.base = next(v['dir'] for v in cls.versions if v.get('base'))

    def test_history_is_all_diff_files(self):
        listing = json.loads((ASSETS / 'versions.json').read_text(encoding='utf-8'))
        later = [v for v in self.versions if not v.get('base')]
        if not listing.get('history'):
            return   # the older way (tests/make_chain_site.py): one diff file per version
        with gzip.open(ASSETS / listing['history'], 'rt', encoding='utf-8') as f:
            history = json.load(f)['diffs']
        self.assertEqual(list(history), [v['dir'] for v in later], 'the diff files of all versions after the base, in order')
        for v in later:
            self.assertEqual(history[v['dir']], self.data[v['dir']], f'{v["dir"]}: history.json.gz differs from its diff file: run exporter/reduce_units.py')

    def test_versions(self):
        self.assertTrue(self.versions, 'versions.json lists no version')
        self.assertTrue(self.versions[0].get('base') and sum(1 for v in self.versions if v.get('base')) == 1, 'exactly one base version, the first one')
        names = [v['version'] for v in self.versions]
        self.assertEqual(names, sorted(names, key=ru.natural), 'oldest first')
        self.assertNotIn('unchanged', json.loads((ASSETS / 'versions.json').read_text(encoding='utf-8')), 'replaced by checkedUpTo')
        self.assertTrue(self.checked and ru.natural(self.checked) >= ru.natural(names[-1]), 'checkedUpTo is the newest version looked at: the newest listed one or a later one')
        checked_date = json.loads((ASSETS / 'versions.json').read_text(encoding='utf-8')).get('checkedUpToDate', '')
        self.assertRegex(checked_date, r'^\d{4}-\d\d-\d\d$', 'checkedUpToDate: the date of checkedUpTo (the header shows it): run exporter/reduce_units.py')
        self.assertGreaterEqual(checked_date, self.versions[-1].get('date', ''), 'checkedUpToDate is not older than the newest version listed')
        for before, v in zip([None, *self.versions], self.versions):
            d = self.data[v['dir']]
            self.assertEqual(d['gameVersion'], v['version'])
            self.assertRegex(v.get('date', ''), r'^(\d{4}-\d\d-\d\d)?$')
            if v.get('base'):
                self.assertTrue(v['file'].endswith('.reduced.json.gz'))
            else:   # against the version before it
                self.assertTrue(v['file'].endswith('.diff.json.gz'))
                self.assertEqual((d['before'], v['changed']), (before['version'], len(d['units'])), v['dir'])
                self.assertTrue(d['units'] or d['removed'] or d.get('engineOnly'), f'{v["dir"]}: an empty diff file')

    def test_reduced_units(self):
        """The chain: every diff file against the units of the version before (the base with the diff files before it applied)."""
        state, icons = {}, {}   # the units of the version before; {icon file: folder}
        plain = lambda x: {k: v for k, v in x.items() if k not in ('icon', 'ownIcon', 'ownPicture')}
        for v in self.versions:
            folder, data = v['dir'], self.data[v['dir']]
            units, is_base = data['units'], folder == self.base
            if is_base:
                self.assertEqual(len(units), data['count'], folder)
            else:   # the units of a diff file: changed or new; the ones that are gone are only names
                self.assertLessEqual(len(units), data['count'], folder)
                self.assertFalse(set(data['removed']) & set(units), folder)
                self.assertTrue(set(data['removed']) <= set(state), folder)
            reduce_units.engine_values(state, data)
            for name, u in units.items():
                self.assertEqual(set(u) - {'icon', 'ownPicture', 'ownIcon'}, FIELDS, name)
                self.assertIn(u['faction'], {'arm', 'cor', 'leg', 'scv', 'rap'}, name)
                self.assertIn(u['category'], CATEGORIES, name)
                self.assertIn(u['tech'], (1, 2, 3), name)
                self.assertTrue(u['name'], name)
                if not is_base and name in state and not u.get('ownPicture') and not u.get('ownIcon') and u.get('icon') == state[name].get('icon'):
                    self.assertNotEqual(plain(u), plain(state[name]), f'{folder}: {name} is the same as in the version before')
                if 'icon' in u:
                    at = folder if is_base or u.get('ownIcon') else icons.get(u['icon'], self.base)
                    self.assertTrue((ASSETS / at / 'images' / 'icons' / u['icon']).exists(), f'{folder}: {name}: icon {u["icon"]}')
            if is_base:
                icons = {u['icon']: folder for u in units.values() if 'icon' in u}
            else:
                icons.update({u['icon']: folder for u in units.values() if u.get('ownIcon')})
            state.update(units)
            for name in data.get('removed', []):
                del state[name]
        self.assertEqual(set(state), bar_common.newest_units(ASSETS), 'newest_units: the same chain')

    def test_plausible_values(self):
        """No negative number, no key of a missing translation as a name, no rate that is 0 while the weapon fires."""
        for folder, data in self.data.items():
            for name, u in data['units'].items():
                self.assertEqual([k for k, v in u.items() if isinstance(v, (int, float)) and v < 0 and k not in ('energyMake',)], [], f'{folder}: {name}')
                self.assertNotIn('units.', u['name'], f'{folder}: {name}')
                for w in [u, *u['weaponList']]:
                    self.assertFalse(w['dps'] and not w['shotsPerSecond'], f'{folder}: {name}: DPS without a rate')

    def test_pictures(self):
        """Every unit of the base has a picture in one of the formats the page tries, every unit of a diff file with ownPicture one in its version's folder;
        the names are lower case (GitHub Pages is case sensitive)."""
        for folder, data in self.data.items():
            images = ASSETS / folder / 'images'
            files = {p.name for p in images.iterdir() if p.is_file()} if images.exists() else set()
            self.assertEqual([f for f in files if f != f.lower()], [], 'upper case in picture names')
            wanted = data['units'] if folder == self.base else [n for n, u in data['units'].items() if u.get('ownPicture')]
            missing = [n for n in wanted if not any(f'{n}.{ext}' in files for ext in ('avif', 'webp', 'png', 'jpg'))]
            self.assertEqual(missing, [], f'{folder}: units without a picture')

    def test_counterparts_and_counters(self):
        newest = bar_common.newest_units(ASSETS)
        counterparts = json.loads((ASSETS / 'counterparts.json').read_text(encoding='utf-8'))['units']
        self.assertTrue(all(isinstance(i, str) and i for i in counterparts.values()))
        self.assertTrue(newest <= set(counterparts), f'units without counterpart id: {sorted(newest - set(counterparts))[:20]}')
        counters = json.loads((ASSETS / 'counters.json').read_text(encoding='utf-8'))['counters']
        unknown = {u for t, by in counters.items() for u in [t, *by]} - newest
        self.assertEqual(unknown, set(), 'counters.json names units the newest version does not know')

    def test_vanilla(self):
        """vanilla.json (exporter/export_vanilla.py): the commanders and a few known units of the plain game in it (Armada, Cortex, Legion), Scavenger copies and Epic units not;
        every step names a known version, the first one is the base."""
        steps = json.loads((ASSETS / 'vanilla.json').read_text(encoding='utf-8'))['versions']
        self.assertEqual(steps[0][0], self.base)
        dirs = [v['dir'] for v in self.versions]
        self.assertTrue(all(d in dirs for d, _ in steps))
        units = set()
        for _, step in steps:
            units |= set(step.get('add', []))
            units -= set(step.get('remove', []))
        self.assertTrue({'armcom', 'corcom', 'legcom', 'armpw', 'corak', 'leggob', 'armbanth', 'corkorg'} <= units, 'units of the plain game missing')
        self.assertFalse(units & {'armpwt4', 'armvadert4', 'armrattet4', 'leggobt3', 'armpw_scav'}, 'extra units counted as vanilla')
        self.assertTrue(all(n.startswith(('arm', 'cor', 'leg')) for n in units))

    def test_unitfiles(self):
        """unitfiles.json (exporter/export_unitfiles.py): every unit of the newest version has its Lua file (a Scavenger copy: the one of its unit), the folders are
        below units/ with their upper and lower case, a move names known versions."""
        files = json.loads((ASSETS / 'unitfiles.json').read_text(encoding='utf-8'))
        self.assertTrue(files['repo'].startswith('https://github.com/'))
        known = files['units']
        missing = sorted(n for n in bar_common.newest_units(ASSETS) if n not in known and n.removesuffix('_scav') not in known)
        self.assertEqual(missing, [], 'units without a Lua file in unitfiles.json')
        self.assertTrue(all(d == 'units' or d.startswith('units/') for d in files['dirs']))
        self.assertTrue(any(d != d.lower() for d in files['dirs']), 'the folders lost their upper case (GitHub needs it)')
        dirs = {v['dir'] for v in self.versions}
        for unit, moves in files['moved'].items():
            self.assertTrue(all(v in dirs for v, _ in moves), f'{unit}: a move names an unknown version')


if __name__ == '__main__':
    unittest.main()
