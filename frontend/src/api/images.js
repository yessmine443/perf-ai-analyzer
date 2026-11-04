import * as images from "../assets/images/index";

// Convertit "imgKey": "spfOne" (venant de l'API) en vraie image importée
export const withImage = (product) => ({
  ...product,
  img: images[product.imgKey],
});