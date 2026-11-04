import fs from "fs";

let src = fs.readFileSync("src/constants/index.js", "utf8");

// 1. Supprimer les imports (les images ne sont pas utilisables dans Node)
src = src.replace(/import[\s\S]*?from\s+["'][^"']+["'];?/g, "");
// 2. Transformer les références d'images en chaînes : img: spfOne -> img: "spfOne"
src = src.replace(/img:\s*(\w+)/g, 'img: "$1"');
// 3. Retirer les "export"
src = src.replace(/export\s+const/g, "const");

const items = new Function(`${src}\nreturn paginationItems;`)();

const catalog = items.map(({ img, ...rest }) => ({ ...rest, imgKey: img }));
fs.writeFileSync("../sut/catalog.json", JSON.stringify(catalog, null, 2));
console.log(`OK : ${catalog.length} produits exportés vers sut/catalog.json`);