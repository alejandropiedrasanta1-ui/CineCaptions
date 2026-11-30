"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[8802],{

/***/ 8802
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   grayscale: () => (/* binding */ grayscale)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(6787);
/* harmony import */ var _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(8197);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_5__ = __webpack_require__(3947);






// src/grayscale.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_5__.Internals;
var grayscaleSchema = {
  amount: _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .colorAmountSchema */ .HQ
};
var resolve = (p) => ({
  amount: p.amount ?? _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .DEFAULT_AMOUNT */ .PQ
});
var validateGrayscaleParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "Grayscale");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.amount, "amount");
  const { amount } = resolve(params);
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .validateUnitInterval */ .yk)(amount, "amount");
};
var grayscale = createEffect({
  type: "dev.remotion.effects.grayscale",
  label: "grayscale()",
  documentationLink: "https://www.remotion.dev/docs/effects/grayscale",
  calculateKey: (params) => {
    const r = resolve(params);
    return `grayscale-${r.amount}`;
  },
  implementations: {
    ...(0,_index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createColorMatrixImplementations */ .O)("grayscale", (params) => {
      const { amount } = resolve(params);
      const red = 0.2126 * amount;
      const green = 0.7152 * amount;
      const blue = 0.0722 * amount;
      return new Float32Array([
        1 - amount + red,
        green,
        blue,
        0,
        red,
        1 - amount + green,
        blue,
        0,
        red,
        green,
        1 - amount + blue,
        0,
        0,
        0,
        amount === 0 ? 1 : 0,
        0
      ]);
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const ctx = target.getContext("2d");
        if (!ctx) {
          throw new Error("Failed to acquire 2D context for grayscale effect. The canvas may have been assigned a different context type.");
        }
        const r = resolve(params);
        ctx.clearRect(0, 0, width, height);
        ctx.filter = `grayscale(${r.amount * 100}%)`;
        ctx.drawImage(source, 0, 0, width, height);
        ctx.filter = "none";
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: grayscaleSchema,
  validateParams: validateGrayscaleParams
});



/***/ }

}]);
//# sourceMappingURL=8802.bundle.js.map