from lesson import summarize,KEYS
def test_learning_counts(tmp_path):
    assert set(KEYS.values())==set("WASD123456")|{"Space","F1","Left","Right"}
    (tmp_path/'actions.csv').write_text('ms,held,x,y,frame\n0,W,,,0.jpg\n15,W Space,,,\n50,,,,\n200,W,,,200.jpg\n')
    assert summarize(tmp_path)==dict(elapsed_ms=200,frames=2,presses={'W':2,'Space':1})
