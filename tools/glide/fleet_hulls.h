// SPDX-License-Identifier: LGPL-2.1-or-later
// High-detail, opaque exterior batches only. Signatures are FNV-1a of
// palette indices, never RGB. Shared trim can narrow an existing group
// but cannot identify a fighter. See tests/test_fleet_runtime.py.
#pragma once
#include "registration.h"
#include "plates.h"

namespace fleet {
using namespace registration;
struct Surface { uint64_t tag; unsigned width, height, owners; };
constexpr Surface surfaces[] = {
    {0x57d6a27ff3a02014ULL,64,16,0x001}, // Poseidon
    {0x79a295bca753da0bULL,128,128,0x001}, // Poseidon
    {0xf1f92d88991b2f9bULL,64,32,0x001}, // Poseidon
    {0x9f19a0571ceaf1e9ULL,16,32,0x001}, // Poseidon
    {0xb7777635340881c3ULL,32,32,0x003}, // Poseidon/Pegasus
    {0x279aa8ec7dd1d7d7ULL,32,64,0x001}, // Poseidon
    {0x7d6309e4e90d38ccULL,64,32,0x001}, // Poseidon
    {0x3db753fe80be6e8fULL,64,128,0x001}, // Poseidon
    {0x9f203e879284d400ULL,32,64,0x001}, // Poseidon
    {0xa5d63a926775a0b3ULL,8,32,0x001}, // Poseidon
    {0xfe2874947d6284ffULL,8,16,0x001}, // Poseidon
    {0x28f4ba5c02a24d77ULL,32,32,0x001}, // Poseidon
    {0xc345f59bc3d7a480ULL,64,16,0x001}, // Poseidon
    {0x3c357a2ae09fa3f3ULL,32,32,0x00f}, // Poseidon/Pegasus/Phoenix/Archangel
    {0x329c98386f026e30ULL,64,16,0x001}, // Poseidon
    {0x5432607e00f9f426ULL,16,32,0x002}, // Pegasus
    {0x740b54c703c73ae5ULL,128,128,0x002}, // Pegasus
    {0x88a5edf659b89facULL,32,128,0x002}, // Pegasus
    {0x4bcba33d12a1f61fULL,64,64,0x002}, // Pegasus
    {0x947c074b22c290daULL,64,16,0x002}, // Pegasus
    {0x85537fb6a6c87934ULL,32,16,0x002}, // Pegasus
    {0x6d3bc2aa8dff25e5ULL,32,32,0x002}, // Pegasus
    {0x77e7cf2e979efa54ULL,64,128,0x002}, // Pegasus
    {0xe3184766055ecd4cULL,64,64,0x002}, // Pegasus
    {0xbe56fa64b56c1a5bULL,64,32,0x002}, // Pegasus
    {0x3a586ef81cc839fdULL,16,16,0x002}, // Pegasus
    {0xcb387af1b12aa3f9ULL,64,32,0x002}, // Pegasus
    {0xdb1094d0bf5111a4ULL,64,64,0x004}, // Phoenix
    {0x73ada5eda820b36dULL,64,64,0x004}, // Phoenix
    {0x95380a5fba70f2b8ULL,64,128,0x004}, // Phoenix
    {0x3fe6f5b4db3b0b03ULL,64,128,0x004}, // Phoenix
    {0x98c14e9657360d38ULL,64,128,0x004}, // Phoenix
    {0xda840f1ebc7cb490ULL,64,64,0x004}, // Phoenix
    {0x0008edf4d3572797ULL,64,128,0x004}, // Phoenix
    {0x6607cfdf5f5e9632ULL,64,128,0x004}, // Phoenix
    {0x707a62d6c84f94adULL,32,128,0x004}, // Phoenix
    {0xe74743eac9413888ULL,64,128,0x004}, // Phoenix
    {0xf5fcafa4f222e39fULL,64,32,0x004}, // Phoenix
    {0xdedfac6107bf0421ULL,32,32,0x004}, // Phoenix
    {0xce0bc50db7d7dcecULL,128,32,0x004}, // Phoenix
    {0x6ef6b5e173e373d9ULL,64,128,0x004}, // Phoenix
    {0x1deb31fd1415f406ULL,32,32,0x004}, // Phoenix
    {0xfc7d908d9721fe5aULL,32,16,0x004}, // Phoenix
    {0x9917c87558610dbbULL,128,256,0x008}, // Archangel
    {0xa6f901c532f0f405ULL,128,32,0x008}, // Archangel
    {0xf3be80829a78767dULL,128,256,0x008}, // Archangel
    {0x96f434026862ef9fULL,32,16,0x008}, // Archangel
    {0x307e39ad45f02e80ULL,64,16,0x008}, // Archangel
    {0x956731ec14111b93ULL,32,32,0x008}, // Archangel
    {0xeb9904a88d723a24ULL,32,32,0x008}, // Archangel
    {0x2f4d9395367fe03bULL,32,16,0x008}, // Archangel
    {0xf0d2fa1ae626805bULL,16,16,0x008}, // Archangel
    {0xee5b48aa5a1a0f28ULL,128,32,0x008}, // Archangel
    {0xd00e2b02e7d1bfc9ULL,128,32,0x008}, // Archangel
    {0xa38909900f08db07ULL,128,32,0x008}, // Archangel
    {0x1d15ec546cd8b340ULL,256,64,0x008}, // Archangel
    {0x9f2dcb972d41e360ULL,128,32,0x008}, // Archangel
    {0xb88b36527d2b393dULL,128,32,0x008}, // Archangel
    {0x77bd6dee27f6b79fULL,16,32,0x008}, // Archangel
    {0x949e80ee4908bd71ULL,32,16,0x008}, // Archangel
    {0xc3608bc497525620ULL,64,64,0x008}, // Archangel
    {0xf9fc941bf2906055ULL,64,64,0x008}, // Archangel
    {0x8ca3eb3202a68ac8ULL,128,32,0x008}, // Archangel
    {0x08fd6b911e23e3a7ULL,16,16,0x008}, // Archangel
    {0x26867dc0e00af0b3ULL,128,128,0x010}, // Cutlass
    {0xfce9201db310e6aeULL,32,32,0x030}, // Cutlass/Battleaxe
    {0x0d08a199523e80a3ULL,32,32,0x030}, // Cutlass/Battleaxe
    {0x7dec46ebe5d66e29ULL,128,128,0x010}, // Cutlass
    {0xa2d6c2e81456f4b4ULL,64,128,0x010}, // Cutlass
    {0x01c710711efdb76aULL,64,128,0x010}, // Cutlass
    {0xd82fcf22a01b7daaULL,128,128,0x010}, // Cutlass
    {0x82bdd93caa53451aULL,128,128,0x010}, // Cutlass
    {0x054faa813f49b08dULL,128,128,0x010}, // Cutlass
    {0x846e1a8ecf1a8ae3ULL,128,128,0x010}, // Cutlass
    {0x51690e908c76872fULL,128,128,0x010}, // Cutlass
    {0x1791610246739f6fULL,128,64,0x010}, // Cutlass
    {0x09bfac0e4c353823ULL,64,128,0x010}, // Cutlass
    {0x5dbb82402a3a6f3dULL,32,32,0x020}, // Battleaxe
    {0x2553ba89ee8317baULL,64,32,0x020}, // Battleaxe
    {0x5a61629dc29254ecULL,64,32,0x020}, // Battleaxe
    {0x29a17bc058fdd1daULL,64,32,0x020}, // Battleaxe
    {0x40a6b38c5d8e5bcaULL,32,64,0x020}, // Battleaxe
    {0x6d7535929172db57ULL,64,32,0x020}, // Battleaxe
    {0xb7e58eba466b8dd4ULL,32,64,0x020}, // Battleaxe
    {0x1a453924bbe0be9aULL,32,64,0x020}, // Battleaxe
    {0x1c9b117a9fb33b41ULL,64,64,0x020}, // Battleaxe
    {0x62ce9c265b2144caULL,64,64,0x020}, // Battleaxe
    {0x4f98681c9ed4fe9bULL,32,32,0x020}, // Battleaxe
    {0x14c8914d80aaab4aULL,64,32,0x020}, // Battleaxe
    {0xc72b02bce559b23eULL,64,32,0x020}, // Battleaxe
    {0x4725fd45b18e72c4ULL,64,32,0x020}, // Battleaxe
    {0xd881d1b35b99964dULL,64,64,0x020}, // Battleaxe
    {0x6270c2568970b3b3ULL,32,32,0x020}, // Battleaxe
    {0x70c89e4bb301ba04ULL,64,32,0x020}, // Battleaxe
    {0xbe2e5ae9012462c8ULL,32,32,0x020}, // Battleaxe
    {0xc454181c994c89fdULL,32,32,0x020}, // Battleaxe
    {0x587829b1bae9c83eULL,64,64,0x020}, // Battleaxe
    {0x548ed8ec55c2d350ULL,32,128,0x020}, // Battleaxe
    {0xd21e764895582912ULL,32,32,0x020}, // Battleaxe
    {0x36b4dd8044aa765eULL,64,128,0x040}, // Mace
    {0x157e11545b265986ULL,64,128,0x040}, // Mace
    {0x20c9afeba0db9d7aULL,128,128,0x040}, // Mace
    {0x938cd9ce87f9ec7eULL,128,128,0x040}, // Mace
    {0x553d3350d4fd8049ULL,64,64,0x040}, // Mace
    {0x16a4b400a5fd4126ULL,128,128,0x040}, // Mace
    {0xa1dfe99cae923d23ULL,128,64,0x040}, // Mace
    {0x0b0d765699f87337ULL,64,128,0x040}, // Mace
    {0x0e03ebb449de9542ULL,128,128,0x040}, // Mace
    {0x2545f750faceef3eULL,128,64,0x040}, // Mace
    {0x7224ef3e87d282bdULL,32,64,0x040}, // Mace
    {0xa22eec773079fb47ULL,32,128,0x080}, // Claymore
    {0xf37e5d82feaa70a4ULL,256,256,0x080}, // Claymore
    {0xc3bf159894ea79d2ULL,256,256,0x080}, // Claymore
    {0x0a01dfb12aa1311dULL,256,256,0x080}, // Claymore
    {0x27f3c1b2ab04e5f9ULL,128,32,0x180}, // Claymore/Warhammer
    {0x2a92e587eb1970eaULL,256,256,0x080}, // Claymore
    {0x9605b28b07b0172dULL,64,16,0x080}, // Claymore
    {0x3f8a3cc469ae5b4aULL,256,256,0x100}, // Warhammer
    {0xd1371613400ce96fULL,256,256,0x100}, // Warhammer
    {0xcdcd11a3276e2a40ULL,256,256,0x100}, // Warhammer
    {0x7a4f2be3eacacff9ULL,64,128,0x100}, // Warhammer
    {0x3e11939b4c874a8cULL,64,64,0x100}, // Warhammer
};

// Rounded distance fingerprints and centroids in the centered hull frame
// (millimetres). No vertex lists, UVs, pixels or indices. Only isolated
// triples of edge lengths on a given material qualify as landmarks.
struct Landmark { unsigned surface; int shortest, middle, longest, x, y, z; };
// Pitch is the authored minus retail nose-to-tail elevation in degrees,
// averaged across LODs. Keep the landmark fit in the retail frame.
struct Profile {
    Hull hull;
    double scale, radius, pitch;
    Landmark marks[24];
    // Near LOD vertical fit about the authored nose-tail line y = slope*z.
    // Solve height against the opaque PAK after applying the profile pitch.
    // Lift in retail metres centres the silhouette across both LODs.
    // Mace uses a partial correction to retain its side projection.
    double height=1, slope=0, lift=0;
};
constexpr Profile profiles[] = {
    {Hull::Poseidon, 0.73609, 8.174, 2.055, { // CLAW
        {2,1195,1238,1628,-155,-346,-5932},
        {6,590,1554,1557,2,-491,5557},
        {6,1065,2783,2783,0,-557,163},
        {1,827,1257,1649,963,1123,-2316},
        {8,1176,1967,2229,-156,-682,-3832},
        {8,1176,2005,2296,178,-536,-2083},
        {1,776,793,1071,1377,832,-4821},
        {1,773,814,1073,-1385,821,-4821},
        {7,663,741,747,2,901,1991},
        {1,805,1253,1649,-960,1117,-2316},
        {1,953,953,962,0,1072,-4811},
        {2,1156,1199,1581,162,784,-5949},
        {7,683,988,988,-2,578,3632},
        {1,732,1306,1793,877,1061,-825},
        {1,712,1305,1791,-871,1061,-825},
        {2,782,879,1284,1593,542,-5736},
        {8,1065,2005,2296,-196,-537,-1415},
        {8,934,1967,2229,196,-607,-4482},
        {6,590,1619,1619,0,-546,4519},
        {1,732,827,1067,783,1162,-1599},
        {2,816,996,1297,-1359,671,-5463},
        {1,712,805,1067,-784,1162,-1599},
        {2,969,1156,1581,-199,810,-5567},
        {2,934,1238,1628,199,-439,-5532},
    }},
    {Hull::Pegasus, 0.76479, 8.643, 3.634, { // BLADE
        {22,881,2281,2437,-3231,-551,-2315},
        {22,825,2281,2419,3250,-551,-2315},
        {26,529,548,834,492,134,643},
        {23,458,635,635,0,964,-3751},
        {16,202,743,777,-609,850,-1719},
        {13,449,512,690,-89,881,673},
        {13,336,467,530,31,269,1756},
        {26,405,801,834,-470,158,734},
        {17,329,538,655,2851,24,-2922},
        {17,313,592,655,-2832,24,-2922},
        {19,293,543,825,3172,-423,-3052},
        {19,293,599,881,-3154,-423,-3052},
        {26,381,601,620,484,568,620},
        {13,280,417,495,233,658,1042},
        {26,290,620,743,-521,508,637},
        {13,449,536,690,85,921,529},
        {13,290,660,732,-160,709,945},
        {26,290,405,529,525,252,880},
        {19,233,293,305,-3398,-388,-2984},
        {18,233,293,305,3398,-388,-2984},
        {26,290,548,801,-536,254,602},
        {13,236,236,336,0,196,1951},
        {26,216,290,381,533,433,822},
        {19,251,476,487,-2815,-67,-3045},
    }, 1.50773552, -0.06570782, .56},
    {Hull::Phoenix, 1.57776, 15.266, -0.857, { // PHOENIX
        {27,1099,1118,2173,-5363,-916,2432},
        {36,2169,2230,2762,6644,-1887,178},
        {33,1826,4841,6572,-911,443,-7677},
        {29,1063,2077,2967,903,481,6810},
        {31,1023,1937,2226,599,2106,76},
        {33,1096,3171,3323,-2184,-20,-2886},
        {33,1806,2870,3323,2595,-226,-2283},
        {40,1792,2240,3424,2714,267,2567},
        {31,1096,3605,4688,-1015,1366,3361},
        {32,2220,6173,8316,669,1340,-4657},
        {33,2150,3783,4351,-649,-1158,-107},
        {27,1119,1119,2179,5320,-916,2432},
        {36,2115,2220,2762,-6650,-1887,161},
        {33,2572,3317,3585,796,-653,4291},
        {40,2624,3468,3569,-3254,257,1574},
        {33,2215,3292,4406,-2080,-652,3507},
        {33,1806,4372,5613,2033,-809,-162},
        {40,794,1042,1656,-4649,-511,-1347},
        {31,1087,4529,4588,1037,1638,2206},
        {33,1096,4841,5523,-1075,179,-5257},
        {34,1868,3697,5563,-1307,1045,1295},
        {27,1560,2490,3635,-684,-307,5949},
        {33,1865,4805,6572,997,440,-7664},
        {31,895,1091,1305,1100,1257,4869},
    }},
    {Hull::Archangel, 1.32425, 13.301, 2.007, { // PEGASUS
        {52,1439,5261,5263,12,-481,-4145},
        {60,754,1272,1928,82,817,5056},
        {58,850,3273,3346,105,831,1174},
        {62,1160,1399,2411,-175,1514,-2877},
        {61,1447,1520,2935,29,679,-5790},
        {13,646,787,794,15,89,6547},
        {60,784,1584,1757,447,515,3880},
        {62,450,802,803,8,1613,-1372},
        {60,784,1723,2095,-325,635,3973},
        {58,548,3276,3346,-128,725,2259},
        {61,452,453,654,13,1224,-4110},
        {13,624,849,1027,112,104,5764},
        {50,384,649,966,-190,1112,89},
        {62,1164,1228,2113,231,1419,-2970},
        {57,748,889,1634,-383,392,-5952},
        {50,488,1128,1549,124,1137,-1902},
        {57,300,330,597,1027,220,-5934},
        {60,558,1928,2429,-47,910,4490},
        {62,654,1160,1164,10,1415,-3674},
        {60,540,1757,2095,-422,423,4446},
        {57,293,656,945,332,-323,-5888},
        {60,540,1584,1722,303,611,4556},
        {57,749,1634,2373,161,425,-5955},
        {57,321,439,448,-843,-184,-5898},
    }},
    {Hull::Cutlass, 1.02621, 9.409, -0.721, { // CUTLESS
        {70,1201,1570,1570,1397,1115,-2627},
        {71,928,1269,1298,431,-121,5186},
        {70,1576,2716,3873,-1004,1260,-4878},
        {69,851,2992,3054,89,1475,1755},
        {74,1201,1789,1966,89,-529,-766},
        {70,1251,1974,2596,-1004,1065,-2877},
        {70,1666,2716,4013,997,1260,-4828},
        {71,984,3066,3902,237,-1028,3627},
        {69,866,1387,2251,-729,1195,-393},
        {69,794,1050,1122,-32,-1914,5151},
        {71,1011,1276,1351,-538,19,4197},
        {69,801,1453,2252,751,1198,-415},
        {71,1031,1276,1351,536,26,4197},
        {69,736,968,1167,-368,-100,-1891},
        {69,723,968,976,11,1333,-1441},
        {72,922,1192,1405,97,785,4437},
        {74,553,1031,1137,64,-879,697},
        {71,905,1046,1386,-474,-278,5143},
        {69,851,2209,2344,135,1691,56},
        {69,647,1003,1161,819,77,-1897},
        {70,1512,1666,1974,997,1065,-3277},
        {64,339,874,1202,-944,-351,2254},
        {69,715,1414,1925,774,989,-1795},
        {69,649,927,1421,-933,597,-1889},
    }},
    {Hull::Battleaxe, 1.22702, 11.320, -3.145, { // MOHAWK
        {65,1009,1282,2015,-1081,309,6264},
        {84,2633,3532,6115,827,-189,-4248},
        {89,1087,2155,3136,6268,-3287,1360},
        {90,1220,2016,2494,-5047,-3814,352},
        {78,2455,2488,2963,-88,3253,1148},
        {90,1442,1548,2989,24,-3010,2340},
        {82,1196,2504,3700,1967,225,3582},
        {91,2337,2586,3308,-4033,-1742,3228},
        {91,1297,1506,2242,1673,-896,-33},
        {90,952,5071,5491,3262,-3682,3025},
        {84,1901,3493,5163,-909,-114,-1667},
        {78,1579,2224,3257,180,2783,4087},
        {80,1183,1290,1295,-1136,419,1192},
        {82,1398,2505,3800,-2053,147,3583},
        {78,1072,2099,2426,90,3754,-1219},
        {91,1909,2402,3528,4126,-1500,2642},
        {85,1089,1312,1721,481,-1356,5608},
        {90,2016,5196,6263,-3143,-3900,1752},
        {90,2016,4933,4951,3206,-3779,762},
        {90,984,4976,5171,-1593,-3346,3739},
        {80,982,1463,1796,1242,626,1258},
        {89,938,2210,3136,-5685,-2130,1389},
        {91,1297,4018,5026,2421,-1044,1908},
        {84,1717,3532,5072,965,-157,-1687},
    }},
    {Hull::Mace, 0.91754, 8.409, 0.409, { // MACE
        {99,1006,1203,1914,-32,1053,-3055},
        {108,1139,1265,2401,635,490,3731},
        {102,1086,1577,1676,-2228,-94,2146},
        {106,1044,1376,1756,455,-833,-540},
        {102,971,1596,1885,2086,-386,1459},
        {108,1088,1237,1626,-817,944,-882},
        {106,939,1246,1251,1339,845,-4890},
        {106,939,1172,1597,-1182,992,-4890},
        {104,1032,1239,2249,396,915,678},
        {105,1154,1701,2367,-421,-931,3357},
        {101,1082,1504,1784,1013,434,-1722},
        {105,958,1212,1854,-1177,-150,-3055},
        {102,936,1909,2321,2005,-445,3626},
        {102,911,1900,2289,-2014,-445,3616},
        {105,940,1204,1819,1208,-147,-3055},
        {106,1081,1376,1609,-874,-772,-540},
        {108,1059,1209,2266,-617,490,3731},
        {108,894,1082,1947,-567,822,1685},
        {108,899,1088,1385,920,944,-536},
        {102,873,952,1174,-1520,-105,1019},
        {105,704,925,1491,298,-609,1100},
        {101,977,1504,1855,-990,411,-2221},
        {100,945,1092,1391,-1468,482,-4015},
        {104,670,931,1186,169,-515,4644},
    }, .922, -0.12741097, -.03},
    {Hull::Claymore, 1.47976, 14.114, -2.422, { // SCARAB
        {111,2299,2326,3567,-1338,-2553,3255},
        {112,1116,1619,2216,2220,-186,-10372},
        {112,1875,9819,10379,-2902,457,-3937},
        {111,1528,1554,1970,162,-810,10243},
        {113,1993,2762,3203,4180,-678,793},
        {113,1509,3148,3455,-526,2433,805},
        {111,1772,6653,6792,2752,-1103,-5218},
        {113,1148,2705,3120,-3698,469,-9136},
        {111,1529,2697,3332,1615,363,5695},
        {115,1606,2105,2737,351,-2810,-1413},
        {115,1401,1512,1783,147,2996,-7788},
        {113,1991,2652,2797,-4325,-595,927},
        {113,1294,4361,4505,-1193,-1991,-6964},
        {113,1362,3266,3803,717,1402,-3717},
        {114,1124,2406,3079,-2124,-236,5560},
        {111,2180,2456,3678,2784,-1967,3772},
        {111,1436,2187,2216,-762,-960,-10290},
        {113,1597,1966,2855,-2633,-2147,-1500},
        {115,1483,2443,2557,294,-2352,5858},
        {111,1752,1845,3547,1557,1034,2943},
        {111,2121,5983,7900,1352,-1020,-7608},
        {111,1782,1785,3501,-1557,1049,2921},
        {112,2422,7401,9819,-2892,102,-6593},
        {111,1305,1595,2462,2558,-1640,-2380},
    }, 1.16341534, -0.09016359, -.45},
    {Hull::Warhammer, 1.25459, 12.561, -1.589, { // WARHAMMR
        {117,1022,2090,2240,-1132,-1024,3437},
        {117,1269,4135,4341,-229,388,-8627},
        {119,1343,1728,2150,193,779,-2250},
        {119,1030,1206,1330,2741,-462,-6265},
        {119,1179,1219,1407,-2729,-460,-6267},
        {117,1336,1404,1542,2046,-808,4407},
        {118,770,1095,1124,3002,213,361},
        {117,1233,1279,1530,-73,436,6085},
        {117,1076,1904,1908,58,1821,-6168},
        {119,1279,1415,1894,-238,-1341,-781},
        {119,1371,2656,2974,218,791,2245},
        {118,2143,2510,3410,416,-436,-5054},
        {117,917,1011,1292,-2058,-416,-2868},
        {117,971,1011,1058,2073,-580,-2867},
        {117,976,1546,1804,974,-1218,2230},
        {117,1528,2476,2722,162,-1435,5638},
        {117,1291,4156,4442,-329,-731,-7251},
        {118,959,2833,3032,-398,-917,-2871},
        {117,880,1741,1779,-216,433,4250},
        {117,1012,1332,1351,-2109,-425,4404},
        {117,1416,2076,2545,276,-1455,3437},
        {119,1229,2491,2735,157,637,-4226},
        {117,1349,4135,4341,203,510,-7255},
        {117,1022,1548,1805,-972,-1217,2230},
    }, 1.19306716, -0.09004081, -.44},
};

// Fit the submitted mesh and its drive sockets together. Keep the measured
// landmark frame rigid for tracking, retries and the CLAW world variant.
inline Frame study(Frame pose) {
    for (const auto& p : profiles) if (p.hull==pose.hull && p.height!=1) {
        Frame retail=pose;
        retail.pitchDown(-p.pitch);
        pose.origin=pose.origin+retail.up*p.lift;
        // y' = slope*z + height*(y - slope*z) leaves the longitudinal
        // chord unchanged. A simple stretch would rotate the nose.
        pose.forward=pose.forward+pose.up*((1-p.height)*p.slope);
        pose.up=pose.up*p.height;
        break;
    }
    return pose;
}

inline const Surface* identify(const materials::Key& k) {
    if (k.format != 5 || !k.palette) return nullptr;
    for (const auto& s : surfaces)
        if (s.tag == k.tag && s.width == k.width && s.height == k.height) return &s;
    return nullptr;
}

struct Basis {
    Vec x, y, z;
    bool make(Vec baseline, Vec side) {
        const double span = baseline.length();
        if (!(span > 2)) return false;
        x = baseline*(1/span);
        const Vec normal = x.cross(side);
        const double height = normal.length();
        if (!(height > .55)) return false;
        z = normal*(1/height);
        y = z.cross(x);
        return true;
    }
    Vec apply(Vec p) const { return x*p.x + y*p.y + z*p.z; }
};

struct Group {
    unsigned palette = 0, owners = 0, distinct = 0, count = 0;
    bool seen[sizeof(surfaces)/sizeof(Surface)]{};
    Region envelope;
    View view{};
    struct Match { Vec local, camera; } matches[24];

    Vec unproject(double x, double y, double q) const {
        const double depth = 1/(q*view.units);
        return {(x-view.x)*depth/focal, (view.y-y)*depth/focal, -depth};
    }

    // Use the widest observed baseline, then the point furthest from it.
    // Map the resulting local basis onto the measured one and check every
    // other landmark independently. Never carry a pose across frames.
    bool fit(Frame& out) const {
        if (!owners || (owners & (owners-1)) || distinct < 3 || count < 4 || envelope.invalid || envelope.edge ||
            envelope.points < 450 || envelope.points > 3000) return false;
        unsigned a=0, b=0, c=0;
        double span=0, area=0;
        for (unsigned i=0; i<count; ++i) for (unsigned j=0; j<i; ++j) {
            const double d=(matches[i].local-matches[j].local).length();
            if (d>span) { span=d; a=i; b=j; }
        }
        const Match& p=matches[a];
        const Vec axis=matches[b].local-p.local;
        for (unsigned i=0; i<count; ++i) {
            const double d=axis.cross(matches[i].local-p.local).length();
            if (d>area) { area=d; c=i; }
        }
        Basis local, camera;
        if (!local.make(axis,matches[c].local-p.local) ||
            !camera.make(matches[b].camera-p.camera,matches[c].camera-p.camera)) return false;
        const Basis rotation{
            camera.apply({local.x.x,local.y.x,local.z.x}),
            camera.apply({local.x.y,local.y.y,local.z.y}),
            camera.apply({local.x.z,local.y.z,local.z.z})};
        const Vec origin=p.camera-rotation.apply(p.local);
        for (unsigned i=0; i<count; ++i)
            if (!((origin+rotation.apply(matches[i].local)-matches[i].camera).length()<.08)) return false;
        const auto& profile=selected();
        const double farDepth=1/(envelope.q0*view.units);
        const double nearDepth=1/(envelope.q1*view.units);
        if (!(farDepth < -origin.z+profile.radius && nearDepth > -origin.z-profile.radius &&
              nearDepth > 2 && farDepth > -origin.z && nearDepth < -origin.z)) return false;
        out={origin,rotation.x,rotation.y,rotation.z,profile.scale,0,0,view,profile.hull};
        out.pitchDown(profile.pitch);
        return true;
    }

    // Called only after intersection has narrowed the nine-bit mask to one.
    const Profile& selected() const {
        unsigned i=0;
        while (!(owners & (1u<<i))) ++i;
        return profiles[i];
    }

    template<class Triangle>
    bool add(const Surface& s, unsigned pal, const Triangle* batch, long n) {
        if (n<1 || n>1000 || !batch || (palette && palette!=pal)) return false;
        palette=pal;
        owners=owners ? owners & s.owners : s.owners;
        if (!owners) return false;
        const unsigned slot=unsigned(&s-surfaces);
        const Profile* profile=(owners & (owners-1)) ? nullptr : &selected();
        if (!seen[slot] && !(s.owners & (s.owners-1))) ++distinct;
        seen[slot]=true;
        for (long i=0; i<n; ++i) {
            const auto& t=batch[i];
            envelope.add(t.ax,t.ay,t.az);
            envelope.add(t.bx,t.by,t.bz);
            envelope.add(t.cx,t.cy,t.cz);
            // Keep staging clipped triangles for the bounded pose hold.
            // fit() still rejects edge observations as fresh solutions.
            if (envelope.invalid || envelope.points>3000) return false;
            if (!profile) continue;
            const Vec a=unproject(t.ax,t.ay,t.az), b=unproject(t.bx,t.by,t.bz),
                      c=unproject(t.cx,t.cy,t.cz);
            const double ab=(a-b).length(), bc=(b-c).length(), ca=(c-a).length();
            const double lo=std::fmin(ab,std::fmin(bc,ca)), hi=std::fmax(ab,std::fmax(bc,ca));
            for (const auto& m : profile->marks) {
                if (m.surface!=slot || std::fabs(lo*1000-m.shortest)>10 ||
                    std::fabs(hi*1000-m.longest)>10 ||
                    std::fabs((ab+bc+ca-lo-hi)*1000-m.middle)>10) continue;
                if (count==24) return false;
                matches[count++]={{m.x*.001,m.y*.001,m.z*.001},(a+b+c)*(1./3)};
                break;
            }
        }
        return true;
    }
};
} // namespace fleet
