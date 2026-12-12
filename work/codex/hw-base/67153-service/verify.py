from walking import HERE,prepare,read,run,spot


def route():
    static=read(HERE.parent/"67153-intro/verified.json")
    assert static["wait"]["eobj"]==2005448 and static["wait"]["level"]==5857899
    assert static["issuers"][1]["callbacks"]["createMarkers"]==[5905865,5901636]
    d=prepare(67153,67154,"Peak",
        spot([1013584,5887960,398,None],1,[[1014545,5911058,398,0],[1014201,5905908,398,1]]),
        [spot([1012657,5857895,398,2],4,[[1014104,5899419,398,3],[1014105,5899424,398,4],[1014106,5899423,398,5]]),
         spot([2005448,5857899,398,6],9,action=12)],15,
        spot([1012661,5857905,400,13],16,gate=False),
        spot([1012661,5857905,400,None],1,[[1012662,5857906,400,0],[1012663,5857907,400,1]],
             [1012446,1012446],[5905865,5901636]))
    assert d["movies"]==[818,819,820] and d["steps"][1]["cast"]["movies"]==[817]
    assert d["door"]["eobj"]==2005449 and d["wind"]==398 and d["area"]==400 and d["gil"]==5000
    return d


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"2a82c2c")
