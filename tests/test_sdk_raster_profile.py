"""Synthetic, never-decoded raster header fixtures; no network or candidate execution."""
from base64 import b64decode
from hashlib import sha256
import json
import random
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zlib import compress, crc32

from sdk import raster_profile as raster
from sdk import verify_candidate as checker
from studio.pipeline import validate_package
from studio.seal import seal

# One-off encodings of a synthetic single coloured pixel. No image library is
# used by the verifier or these tests, and compressed pixel data is never read
# through a decoder. The fixtures are not sourced from any external artwork.
JPEG = b64decode('/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDvaKKK/Pj6o//Z')
WEBP = b64decode('UklGRjwAAABXRUJQVlA4IDAAAADQAQCdASoBAAEAAUAmJaACdLoB+AADsAD+9G0H/t2f12f12f9e3/5xLHU7u0AAAAA=')
WEBP_LOSSLESS = b64decode('UklGRh4AAABXRUJQVlA4TBEAAAAvAAAAAAdQ2v6Xp/+BiOh/AAA=')
WEBP_ALPHA = b64decode('UklGRlgAAABXRUJQVlA4WAoAAAAQAAAAAAAAAAAAQUxQSAIAAAAAfVZQOCAwAAAA0AEAnQEqAQABAAFAJiWgAnS6AfgAA7AA/vRtB/7dn9dn9dn/Xt/+cSx1O7tAAAAA')


def chunk(kind, data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',crc32(kind+data)&0xffffffff)


def png(w=1,h=1,extra=b'',payload=None):
    # For 1×1 this is a valid RGB pixel stream. Larger dimensions in tests
    # deliberately use only a header fixture; no full pixel data is generated.
    data=compress(b'\x00\xff\xb4\x3c') if payload is None else payload
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+extra+chunk(b'IDAT',data)+chunk(b'IEND',b'')


def jpeg_size(w,h):
    start=JPEG.index(b'\xff\xc0')
    raw=bytearray(JPEG);raw[start+5:start+9]=struct.pack('>HH',h,w);return bytes(raw)


def riff(*chunks):
    data=b'WEBP'+b''.join(chunks);return b'RIFF'+struct.pack('<I',len(data))+data


def riff_chunk(kind,data):
    return kind+struct.pack('<I',len(data))+data+(b'\x00' if len(data)%2 else b'')


def vp8_size(w,h):
    data=bytearray(WEBP[20:]);data[6:10]=struct.pack('<HH',w,h);return riff(riff_chunk(b'VP8 ',bytes(data)))


def extended(w,h,flags=0):
    return riff_chunk(b'VP8X',bytes([flags,0,0,0])+(w-1).to_bytes(3,'little')+(h-1).to_bytes(3,'little'))


class RasterHeaderTests(unittest.TestCase):
    def reject(self, extension, data, code='image-format'):
        with self.assertRaises(raster.RasterError) as caught:raster.inspect(extension,data)
        self.assertEqual(caught.exception.code,code)

    def test_valid_static_headers(self):
        for extension,data in [('png',png()),('jpg',JPEG),('webp',WEBP),('webp',WEBP_LOSSLESS),('webp',WEBP_ALPHA)]:
            with self.subTest(extension=extension,length=len(data)):
                self.assertEqual(raster.inspect(extension,data),(1,1))
        self.assertEqual(raster.inspect('png',png(2048,2048)),(2048,2048))
        self.assertEqual(raster.inspect('jpg',jpeg_size(4096,1024)),(4096,1024))
        self.assertEqual(raster.inspect('webp',vp8_size(1024,4096)),(1024,4096))

    def test_wrong_extension_truncation_and_trailing(self):
        samples={'png':png(),'jpg':JPEG,'webp':WEBP}
        for extension,data in samples.items():
            with self.subTest(extension=extension):
                self.reject(extension,b'not an image')
                for wrong,other in samples.items():
                    if wrong!=extension:self.reject(extension,other)
                for i in range(len(data)):
                    with self.subTest(length=i):self.reject(extension,data[:i])
                self.reject(extension,data+b'trailing')

    def test_invalid_dimensions_all_formats(self):
        for extension,builder in [('png',png),('jpg',jpeg_size),('webp',vp8_size)]:
            for w,h in [(0,1),(1,0),(4097,1),(1,4097),(4096,1025),(2049,2049),(60000 if extension!='webp' else 12000,1)]:
                with self.subTest(extension=extension,w=w,h=h):self.reject(extension,builder(w,h),'image-dimensions')
        self.reject('png',png(0xffffffff,0xffffffff),'image-dimensions')
        self.reject('webp',riff(extended(0xffffff,0xffffff),WEBP[12:]),'image-dimensions')
        lossless=riff(riff_chunk(b'VP8L',b'\x2f'+((4096)|((1-1)<<14)).to_bytes(4,'little')+b'bytes'))
        self.reject('webp',lossless,'image-dimensions')

    def test_png_bad_framing_animation_crc_and_missing_data(self):
        self.reject('png',png(extra=chunk(b'acTL',struct.pack('>II',1,0))),'image-animation')
        for tag in (b'fcTL',b'fdAT'):self.reject('png',png(extra=chunk(tag,b'fixture')),'image-animation')
        raw=bytearray(png());raw[29]^=1;self.reject('png',bytes(raw))
        raw=bytearray(png());raw[8:12]=(0xffffffff).to_bytes(4,'big');self.reject('png',bytes(raw))
        self.reject('png',png()[:33]+chunk(b'IEND',b''))
        self.reject('png',png(extra=chunk(b'ABCD',b'')))
        self.reject('png',png()[:33]+chunk(b'IHDR',b'\x00'*13)+png()[33:])
        self.reject('png',png()[:33]+chunk(b'IDAT',b'')+chunk(b'tEXt',b'key\x00value')+png()[33:])

    def test_jpeg_bad_segments_and_multiple_frames(self):
        start=JPEG.index(b'\xff\xc0');raw=bytearray(JPEG);raw[start+2:start+4]=b'\xff\xff';self.reject('jpg',bytes(raw))
        raw=bytearray(JPEG);raw[start+1]=0xc3;self.reject('jpg',bytes(raw))
        length=int.from_bytes(JPEG[start+2:start+4],'big');frame=JPEG[start:start+2+length]
        self.reject('jpg',JPEG[:start]+frame+JPEG[start:])
        self.reject('jpg',JPEG[:start]+JPEG[start+2+length:])
        self.reject('jpg',JPEG[:2]+b'\xff\xdc\x00\x04\x00\x01'+JPEG[2:])

    def test_webp_layout_animation_and_size_mismatch(self):
        self.reject('webp',riff(extended(1,1,2),WEBP[12:]),'image-animation')
        for tag in (b'ANIM',b'ANMF'):self.reject('webp',riff(extended(1,1),riff_chunk(tag,b'fixture'),WEBP[12:]),'image-animation')
        self.reject('webp',riff(extended(2,1),WEBP[12:]))
        self.reject('webp',riff(WEBP[12:],WEBP[12:]))
        self.reject('webp',riff(WEBP[12:],extended(1,1)))
        raw=bytearray(WEBP);raw[16:20]=(0xffffffff).to_bytes(4,'little');self.reject('webp',bytes(raw))
        self.reject('webp',riff(riff_chunk(b'VP8L',b'\x2f'+(1<<29).to_bytes(4,'little'))))
        self.reject('webp',riff(extended(1,1,0x80),WEBP[12:]))
        raw=bytearray(WEBP_LOSSLESS);raw[-1]=1;self.reject('webp',bytes(raw))

    def test_deterministic_malformed_short_headers_are_bounded(self):
        rng=random.Random(241226)
        for extension,prefix in [('png',b'\x89PNG\r\n\x1a\n'),('jpg',b'\xff\xd8'),('webp',b'')]:
            for _ in range(5000):
                raw=rng.randbytes(rng.randrange(512))
                data=b'RIFF'+struct.pack('<I',4+len(raw))+b'WEBP'+raw if extension=='webp' else prefix+raw
                try:
                    w,h=raster.inspect(extension,data)
                    self.assertTrue(1<=w<=4096 and 1<=h<=4096 and w*h<=4_194_304)
                except raster.RasterError:
                    pass

    def test_complexity_bound_and_input_type(self):
        self.reject('png',png(extra=chunk(b'tEXt',b'')*(raster.MAX_STEPS+1)),'image-complexity')
        self.reject('png',b'x'*(2*1024*1024+1))
        self.reject('png',bytearray(png()))
        self.reject('gif',b'GIF89a')


class RasterChecklistTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.folder=Path(temporary.name).resolve()/'raster-test';self.folder.mkdir()
        (self.folder/'manifest.json').write_text(json.dumps({
            'schema':1,'slug':'raster-test','title':'Image locale test','category':'logique','design_id':'controle-raster-test',
            'objective':'Contrôler les ressources du test.', 'rules':['Lire un fichier local.'],'controls':['Choisir un fichier.'],
            'origin':{'type':'original','author':'Auteur fictif','rights_note':'Fixture synthétique, aucun contenu externe.'},'files':{}}))
        self.html()
        (self.folder/'game.js').write_text('throw Error("Never execute");')
        seal(self.folder)

    def html(self, valid=True):
        policy='default-src \'none\'; script-src \'self\'; style-src \'self\'; base-uri \'none\'; form-action \'none\'; img-src \'self\''
        meta=f'<meta http-equiv="Content-Security-Policy" content="{policy}">' if valid else ''
        (self.folder/'index.html').write_text('<!doctype html><html lang="fr"><head><meta charset="utf-8">'+meta+'<title>Fixture</title></head><body><script src="game.js"></script></body></html>')

    def asset(self,name,data):
        (self.folder/name).write_bytes(data);seal(self.folder)

    def report(self):
        # No writes to original files, no socket/subprocess or execution.
        before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in self.folder.iterdir()}
        with patch('socket.socket.connect',side_effect=AssertionError('network forbidden')),patch('subprocess.Popen',side_effect=AssertionError('execution forbidden')):
            report=checker.verify(self.folder)
        self.assertEqual(before,{p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in self.folder.iterdir()})
        self.assertFalse(report['publication_allowed']);self.assertFalse(report['candidate_executed']);return report

    def test_no_raster_and_valid_dimensions_report(self):
        result=self.report();self.assertEqual(result['checks']['raster-profile'],'not-applicable');self.assertEqual(result['raster_assets'],[]);self.assertEqual(result['raster_pixels'],0)
        for name,data in [('a.png',png()),('b.jpg',JPEG),('c.webp',WEBP)]:self.asset(name,data)
        result=self.report();self.assertEqual(result['checks'],{'pipeline':'passed','html-profile':'passed','raster-profile':'passed'})
        self.assertEqual(result['raster_pixels'],3)
        self.assertEqual(result['raster_assets'],[dict(file=n,format=n.rsplit('.',1)[1],width=1,height=1,pixels=1) for n in ('a.png','b.jpg','c.webp')])
        self.assertEqual(result['package'],validate_package(self.folder));self.assertEqual(result['manifest_sha256'],sha256((self.folder/'manifest.json').read_bytes()).hexdigest())
        self.assertEqual(result,self.report())

    def test_header_pass_does_not_assert_pixel_integrity(self):
        # Valid container framing and bounded IHDR, deliberately invalid
        # compressed IDAT. The profile does not decode or certify image pixels.
        self.asset('carte.png',png(payload=b'not a compressed pixel stream'))
        result=self.report()
        self.assertEqual(result['checks']['raster-profile'],'passed')
        self.assertTrue(any('intégrité réelle' in item for item in result['manual_review_required']))
        self.assertFalse(result['publication_allowed']);self.assertFalse(result['candidate_executed'])

    def test_raster_failure_independent_of_html_and_cli_exit(self):
        self.asset('carte.png',b'fictitious-invalid-image');result=self.report()
        self.assertEqual(result['checks'],{'pipeline':'passed','html-profile':'passed','raster-profile':'failed'})
        self.assertEqual(result['findings'],[dict(severity='error',code='image-format',file='carte.png',message=str(raster.RasterError('image-format')))])
        cli=subprocess.run([sys.executable,'-m','sdk.verify_candidate',str(self.folder)],capture_output=True,text=True,check=False)
        self.assertEqual(cli.returncode,1);self.assertEqual(json.loads(cli.stdout),result);self.assertEqual(cli.stderr,'')
        self.asset('carte.png',png());self.html(valid=False);seal(self.folder);result=self.report()
        self.assertEqual(result['checks']['html-profile'],'failed');self.assertEqual(result['checks']['raster-profile'],'passed')

    def test_total_budget_counts_each_declared_asset(self):
        for name in ('a.png','b.png'):self.asset(name,png(2048,2048))
        result=self.report();self.assertEqual(result['raster_pixels'],raster.MAX_PACKAGE_PIXELS);self.assertEqual(result['checks']['raster-profile'],'passed')
        self.asset('c.png',png());result=self.report();self.assertEqual(result['raster_pixels'],raster.MAX_PACKAGE_PIXELS+1);self.assertEqual(result['checks']['raster-profile'],'failed');self.assertIn('image-budget',{x['code'] for x in result['findings']})

    def test_hash_failure_never_checks_raster_source(self):
        self.asset('carte.png',png());(self.folder/'carte.png').write_bytes(b'tampered')
        with patch.object(checker,'inspect',side_effect=AssertionError('must not inspect')) as inspect:
            result=self.report();inspect.assert_not_called()
        self.assertEqual(result['checks'],{'pipeline':'failed','html-profile':'not-run','raster-profile':'not-run'})

    def test_snapshot_asset_hash_rechecked_before_inspect(self):
        self.asset('carte.png',png())
        original=checker.read_limited
        def changed(path,limit):
            if path.name=='carte.png':return b'fictional-modified-snapshot'
            return original(path,limit)
        with patch.object(checker,'read_limited',side_effect=changed),patch.object(checker,'inspect',side_effect=AssertionError('must not inspect')) as inspect:
            result=self.report();inspect.assert_not_called()
        self.assertEqual(result['checks']['html-profile'],'passed');self.assertEqual(result['checks']['raster-profile'],'failed');self.assertIn('read-failed',{x['code'] for x in result['findings']})
