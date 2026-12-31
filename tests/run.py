"""Check the exact installable archive, including its Lua specialization."""
from pathlib import Path
import json
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'build' / 'FS25_R3DAuflieger.zip'


def run():
    with ZipFile(PACKAGE) as z:
        names = {p.name for p in (ROOT / 'mod').iterdir() if not p.name.startswith('.')}
        assert len(z.namelist()) == len(names) == 18 and set(z.namelist()) == names
        for name in names:
            assert z.read(name) == (ROOT / 'mod' / name).read_bytes(), name
            if name.endswith('.dds'):
                assert z.read(name).startswith(b'DDS ')
        desc = ET.fromstring(z.read('modDesc.xml'))
        assert desc.findtext('author') == 'R3D42'
        assert desc.findtext('version') == '1.2.0.0'
        assert desc.find('multiplayer').get('supported') == 'false'
        assert [x.get('xmlFilename') for x in desc.find('storeItems')] == ['r3dSK30.xml','r3dTD20.xml']
        assert [x.get('filename') for x in desc.find('extraSourceFiles')] == ['R3DParkHold.lua']
        assert {n for n in names if n.endswith('.lua')} == {'R3DSideHold.lua','R3DParkHold.lua'}
        for name in ('R3DSideHold.lua','R3DParkHold.lua'):
            assert all(key not in z.read(name) for key in (b'print(', b'Logging.', b'WheelPhysics', b'getWheelShapeAxleSpeed'))
        assert b'addImpulse' not in z.read('R3DParkHold.lua')
        td = ET.fromstring(z.read('r3dTD20.xml'))
        assert td.get('type')=='dolly' and td.findtext('storeData/name')=='R3D TD 20'
        assert td.findtext('storeData/price')=='21500' and td.findtext('storeData/category')=='misc'
        assert td.findtext('storeData/image') in names
        dolly_scene = ET.fromstring(z.read(td.findtext('base/filename')))
        assert dolly_scene.find('Shapes').get('externalShapesFile') in names
        assert {f.get('filename').replace('.png','.dds') for f in dolly_scene.find('Files')
                if not f.get('filename').startswith('$data/')} <= names
        assert td.find('attachable/inputAttacherJoints/inputAttacherJoint').get('jointType')=='trailer'
        assert td.find('attacherJoints/attacherJoint').get('jointType')=='semitrailer'
        assert len(td.findall('connectionHoses/hose'))==5 and len(td.findall('connectionHoses/target'))==4
        for group,count in [('baseColor',13),('designColor',13),('rimColor',5)]:
            assert len(td.findall(f'{group}Configurations/{group}Configuration'))==count
        kind = desc.find('vehicleTypes/type')
        spec = desc.find('specializations/specialization')
        assert kind.get('parent') == 'trailer'
        assert kind.find('specialization').get('name') == spec.get('name') == 'r3dSideHold'
        assert spec.get('className') == 'R3DSideHold'
        v = ET.fromstring(z.read(desc.find('storeItems/storeItem').get('xmlFilename')))
        assert kind.get('name') == v.get('type') == 'r3dSK30'
        assert v.find('attachable/inputAttacherJoints/inputAttacherJoint').get('jointType') == 'semitrailer'
        assert v.findtext('storeData/price') == '39500'
        scene = ET.fromstring(z.read(v.findtext('base/filename')))
        assert scene.find('Shapes').get('externalShapesFile') in names
        assert {f.get('filename').replace('.png', '.dds') for f in scene.find('Files')
                if not f.get('filename').startswith('$data/')} <= names
        # Graphics stay on the swinging lower panels for both body heights.
        options = v.findall('designConfigurations/designConfiguration')
        assert [o.get('name') for o in options] == [
            '$l10n_r3dPlain', '$l10n_r3dPrintBlack', '$l10n_r3dPrintWhite']
        assert [o.get('isDefault') for o in options] == ['true', 'false', 'false']
        materials = {m.get('materialId'): m for m in scene.find('Materials')}
        for side in ('Left','Right'):
            key = 'print' + side
            group = scene.find(f"Scene//*[@name='leaf{side}']/TransformGroup[@name='{key}']")
            assert group.get('visibility') == 'false' and len(group) == 3
            ink, white, red = [group.find(f"Shape[@name='{key}_print{c}']") for c in ('Ink','White','Red')]
            assert ink.get('shapeId') == white.get('shapeId') != red.get('shapeId')
            assert red.get('visibility','true') == 'true'
            for shape, color in [(ink, '0.009 0.011 0.014'), (white, '0.92 0.92 0.92'), (red, '0.79 0.027 0.006')]:
                material = materials[shape.get('materialIds')]
                assert material.find("CustomParameter[@name='colorScale']").get('value') == color
            for i, option in enumerate(options):
                assert option.get('price') == '0'
                active = {item.get('node'): item.get('visibilityActive') == 'true' for item in option}
                assert active[key] == (i != 0)
                assert active[ink.get('name')] == (i == 1) and active[white.get('name')] == (i == 2)
                assert red.get('name') not in active
        wheels = v.findall('wheels/wheelConfigurations/wheelConfiguration')
        assert [w.get('brand') for w in wheels] == ['CONTINENTAL','MICHELIN','BKT','ALLIANCE']
        for left,right in zip(wheels,td.find('wheels/wheelConfigurations'),strict=True):
            assert left.attrib==right.attrib
            assert len(right.find('wheels'))==4
            for a,b in zip(left.find('wheels'),right.find('wheels'),strict=True):
                assert a.attrib==b.attrib
        for w in wheels:
            assert [p.get('repr') for p in w.findall('wheels/wheel/physics')] == [
                'wheel1Left','wheel1Right','wheel2Left','wheel2Right']
        assert len(v.findall('baseColorConfigurations/baseColorConfiguration')) == 12
        assert len(v.findall('designColorConfigurations/designColorConfiguration')) == 13
        assert len(v.findall('rimColorConfigurations/rimColorConfiguration')) == 5
        units = v.findall('.//fillUnitConfiguration')
        assert [u.get('price') for u in units] == ['0','3200']
        for unit, liters in zip(units, ['30000','40000']):
            fill = unit.find('fillUnits/fillUnit')
            assert fill.get('capacity') == liters and fill.get('fillTypeCategories') == 'BULK'
        sets = v.findall('configurationSets/configurationSet')
        assert len(sets) == 2
        for i, config in enumerate(sets, 1):
            assert {c.get('name'):int(c.get('index')) for c in config} == dict(fillUnit=i, fillVolume=i)
        tips = v.findall('.//tipSide')
        outlets = v.findall('dischargeable/dischargeNode')
        assert len(tips) == len(outlets) == 3
        for i, side in enumerate(('Rear','Left','Right')):
            tip = tips[i]
            name = 'tipAnimation' + side
            assert tip.get('dischargeNodeIndex') == str(i+1)
            assert tip.find('animation').get('name') == name
            assert outlets[i].get('node') == 'discharge' + side
            assert outlets[i].get('allowAIDischarge') == ('true' if i == 0 else 'false')
            anim = v.find(f"animations/animation[@name='{name}']")
            assert not any(p.get('node','').startswith('Top') for p in anim)
            parts = [p for p in anim if p.get('startTipSideEmptyFactor') is not None]
            rates = [float(p.get('endTipSideEmptyFactor')) for p in parts]
            assert rates == sorted(rates) and rates[0] == .02 and rates[-1] == 1
            assert float(parts[0].get('endTime')) == 4.2
        with tempfile.TemporaryDirectory() as temp:
            script = Path(temp) / 'R3DSideHold.lua'
            assert spec.get('filename') == script.name
            script.write_bytes(z.read(script.name))
            result = json.loads(subprocess.check_output(['lua', ROOT/'tests/check_side_hold.lua', script, 'quiet']))
            assert result['simulated_runs'] == 12
            parking = Path(temp)/'R3DParkHold.lua'
            parking.write_bytes(z.read(parking.name))
            subprocess.run(['lua', ROOT/'tests/check_park_hold.lua',parking],check=True)
    print('OK: ZIP, TD 20 couplings and parking, SK 30, three print options, two bodies, four tire sets, three tip sides and twelve Lua simulations')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run tests with assertions enabled')
    run()
