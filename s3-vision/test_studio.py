import os,time

from studio import *
app=QApplication([])
app.setFont(QFont('Microsoft YaHei UI',10))
app.setStyleSheet(STYLE)
rendered=[]
class BenchStudio(Studio):
    def frame(self,packet):
        before=self.frames,self.start_t
        super().frame(packet)
        if before!=(self.frames,self.start_t):
            rendered.append(time.perf_counter())
w=BenchStudio(True)
w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
def wait(pred,sec=9):
    t=time.monotonic()
    while not pred():
        app.processEvents()
        time.sleep(.004)
        if time.monotonic()-t>sec:raise TimeoutError(w.console.toPlainText()[-520:])
try:
    bench='--bench' in sys.argv
    cases=list(w.examples)
    if bench:cases.append(None)
    for i,p in enumerate(cases):
        rendered.clear()
        if i:
            if p is None:
                w.load(w.examples[0].read_text(encoding='utf8').replace('sensor.QVGA','sensor.VGA'),'bench_vga.py')
            else:w.example(p)
            w.run()
        wait(lambda:w.frames and w.fps.text().endswith(' FPS') and w.fps.text()[0].isdigit())
        if bench and (i in (0,5,6) or p is None):
            import statistics
            wait(lambda:len(rendered)>=331,45)
            intervals=[(b-a)*1000 for a,b in zip(rendered[30:330],rendered[31:331])]
            print("Studio 300 frames",300000/sum(intervals),"fps, ms median,p95",statistics.median(intervals),sorted(intervals)[284],flush=True)
        print(i,w.res.text(),w.fps.text(),flush=True)
        w.stop()
        wait(lambda:w.mode=='ready')
    if '--p6' in sys.argv:
        assert len(w.image_examples)==5
        for p in w.image_examples:
            rendered.clear()
            w.example(p)
            w.run()
            wait(lambda:len(rendered)>=15,25)
            print("PASS",p.name,w.res.text(),len(rendered),flush=True)
            w.stop()
            wait(lambda:w.mode=='ready')
    w.cmd.setText("print(6*7)")
    w.command()
    wait(lambda:w.mode=='ready')
    assert '42' in w.console.toPlainText()
    w.load("print('hi')\nraise ValueError('expected-test-error')","test.py")
    w.run()
    wait(lambda:w.mode=='ready')
    assert 'expected-test-error' in w.console.toPlainText()
    w.toggle()
    wait(lambda:w.mode=='off')
    w.toggle()
    wait(lambda:w.mode=='ready')
    w.example(w.examples[0])
    w.run()
    wait(lambda:w.frames>=3)
    w.stop()
    wait(lambda:w.mode=='ready')
    w.toggle()
    wait(lambda:w.mode=='off')
    print('Console, error, disconnect, reconnect, replay OK')
finally:
    w.edit.document().setModified(False)
    w.close()
    w.worker.wait(10000)
