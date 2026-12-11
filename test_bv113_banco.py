import hashlib,json,tempfile,unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from PIL import Image,ImageDraw
from banco_visual_bv113 import conservar,restaurar,carpeta,diversidad

class BV113(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.src=self.root/"src"
        self.src.mkdir()
        self.tema="Tema de prueba"
        self.fotos=[]
        for i in range(3):
            p=self.src/f"foto_{i}.png"
            im=Image.new("RGB",(300,400),"navy")
            ImageDraw.Draw(im).rectangle((30+i*35,50,100+i*35,200),fill="white")
            im.save(p)
            self.fotos.append({"archivo":p.name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
        self.data={"tema":self.tema,"verificado_utc":datetime.now(timezone.utc).isoformat(),"fotos":self.fotos}
        self.escribir()
    def escribir(self):
        (self.src/"manifest.json").write_text(json.dumps(self.data))
    def test_restauracion_y_fecha_original(self):
        info=conservar("dato_nebular",self.tema,self.src,self.root/"banco")
        self.assertEqual(len(info["diversidad"]["imagenes"]),3)
        dest=self.root/"dest"
        self.assertTrue(restaurar("dato_nebular",self.tema,dest,self.root/"banco"))
        self.assertEqual(json.loads((dest/"manifest.json").read_text()),self.data)
        self.assertFalse(restaurar("alerta_binaria",self.tema,dest,self.root/"banco"))
        self.assertFalse(restaurar("dato_nebular","Otro tema",dest,self.root/"banco"))
    def test_manipulacion(self):
        conservar("dato_nebular",self.tema,self.src,self.root/"banco")
        (carpeta("dato_nebular",self.tema,self.root/"banco")/"foto_0.png").write_bytes(b"modificada")
        self.assertFalse(restaurar("dato_nebular",self.tema,self.root/"dest",self.root/"banco"))
    def test_caducidad_y_rutas(self):
        self.data["verificado_utc"]=(datetime.now(timezone.utc)-timedelta(days=8)).isoformat()
        self.escribir()
        with self.assertRaises(ValueError):conservar("dato_nebular",self.tema,self.src,self.root/"banco")
        self.data["verificado_utc"]=datetime.now(timezone.utc).isoformat()
        self.data["fotos"][0]["archivo"]="../foto_0.png"
        self.escribir()
        with self.assertRaises(ValueError):conservar("dato_nebular",self.tema,self.src,self.root/"banco")
    def test_duplicadas_detectadas(self):
        a=Image.new("RGB",(300,400),"navy")
        r=diversidad([a,a.copy()])
        self.assertEqual(len(r["pares_similares"]),1)
        self.assertTrue(r["pares_similares"][0]["exacta"])
