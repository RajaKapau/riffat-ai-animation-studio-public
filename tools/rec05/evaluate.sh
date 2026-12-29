source ./env
d=$B/r54b1
test -s hair/E/poses.npz
PYTHONPATH=$B/r54b:$d python3 $d/metrics.py $W/hair E
