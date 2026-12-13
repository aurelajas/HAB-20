# usage: mawk -v X0= -v X1= -v Y0= -v Y1= -v Z0= -v Z1= -f objbox.awk big.obj > out.obj ; group list on stderr
function flush(   i,n,j,a,parts,line,out) {
  if (ng > 0 && nvg > 0 && maxx >= X0 && minx <= X1 && maxy >= Y0 && miny <= Y1 && maxz >= Z0 && minz <= Z1 && (maxx-minx) < 45 && (maxy-miny) < 45) {
    print gline; kept++
    for (i = 1; i <= nl; i++) {
      line = buf[i]
      if (substr(line,1,2) == "f ") {
        n = split(line, parts, " "); out = "f"
        for (j = 2; j <= n; j++) { split(parts[j], a, "/"); out = out " " (a[1]-vbase+ov) "/" (a[2]-vtbase+ovt) }
        print out
      } else print line
    }
    ov += nvg; ovt += nvtg
    printf("%s | %.2f %.2f %.2f | %.2f %.2f %.2f | %d\n", gline, minx,miny,minz,maxx,maxy,maxz,nvg) > "/dev/stderr"
  }
  vbase += nvg; vtbase += nvtg; nl = 0; nvg = 0; nvtg = 0
  minx = 1e9; miny = 1e9; minz = 1e9; maxx = -1e9; maxy = -1e9; maxz = -1e9
}
BEGIN { minx = 1e9; miny = 1e9; minz = 1e9; maxx = -1e9; maxy = -1e9; maxz = -1e9; print "mtllib apartment.mtl" }
{
  c = substr($0,1,2)
  if (c == "v ") { nvg++; x=$2+0; y=$3+0; z=$4+0; if(x<minx)minx=x; if(x>maxx)maxx=x; if(y<miny)miny=y; if(y>maxy)maxy=y; if(z<minz)minz=z; if(z>maxz)maxz=z; buf[++nl]=$0 }
  else if (c == "vt") { nvtg++; buf[++nl]=$0 }
  else if (c == "f ") { buf[++nl]=$0 }
  else if (c == "g ") { flush(); gline=$0; ng++ }
  else if (c == "us") { buf[++nl]=$0 }
}
END { flush(); printf("groups %d kept %d\n", ng, kept) > "/dev/stderr" }
